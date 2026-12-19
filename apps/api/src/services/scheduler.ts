import { prisma } from '../utils/prisma'
import { EmailService } from './email'

let isRunning = false
let checkInterval: NodeJS.Timeout | null = null

export const SchedulerService = {
  /**
   * Starts the background scheduler loop
   */
  start: () => {
    if (isRunning) return
    isRunning = true
    console.log('⏰ Background Scheduler Service Started.')

    // Optional startup test run — development only and opt-in, so production
    // never e-mails (or stores) test reports on every boot.
    if (process.env.NODE_ENV !== 'production' && process.env.SCHEDULER_STARTUP_REPORT === 'true') {
      setTimeout(async () => {
        console.log('🤖 Running startup test report generation...')
        try {
          await SchedulerService.runWeeklyJob(true)
        } catch (err: any) {
          console.error('Error running test scheduler job:', err.message)
        }
      }, 5000)
    }

    // Check time every hour
    checkInterval = setInterval(async () => {
      const now = new Date()
      const day = now.getDay() // 0 = Sunday, 1 = Monday
      const hour = now.getHours()

      // Run on Mondays at 08:00 AM
      if (day === 1 && hour === 8) {
        console.log('⏰ Monday 08:00 AM reached. Triggering weekly reports...')
        try {
          await SchedulerService.runWeeklyJob()
        } catch (err: any) {
          console.error('Scheduler Weekly Job Failed:', err.message)
        }
      }
    }, 60 * 60 * 1000)
  },

  /**
   * Stop the scheduler
   */
  stop: () => {
    if (checkInterval) {
      clearInterval(checkInterval)
      checkInterval = null
    }
    isRunning = false
    console.log('⏰ Scheduler Service Stopped.')
  },

  /**
   * Runs the weekly report compile & send process
   */
  runWeeklyJob: async (isTest = false) => {
    const radios = await prisma.radio.findMany({
      include: {
        members: { include: { user: true } },
        adSpots: { include: { advertiser: true } },
      },
    })

    if (radios.length === 0) {
      console.log('No radios found in DB. Skipping reports.')
      return
    }

    for (const radio of radios) {
      // 1. Gather stats
      const totalTracks = await prisma.track.count({ where: { radioId: radio.id, isActive: true } })
      const activeAdSpots = radio.adSpots.filter((s) => s.isActive).length

      // Real figures only — reports are sent to clients and advertisers.
      const since = new Date(Date.now() - 24 * 60 * 60 * 1000)
      const [listenersToday, tracksPlayedToday] = await Promise.all([
        prisma.listenerSession.count({ where: { radioId: radio.id, connectedAt: { gte: since } } }),
        prisma.playHistory.count({ where: { radioId: radio.id, playedAt: { gte: since } } }),
      ])
      const reportStats = {
        stationName: radio.name,
        listenersToday,
        peakToday: 0, // concurrent-peak tracking not implemented yet (see PLANO_IMPLEMENTACAO Fase 3)
        tracksPlayedToday,
        totalTracks,
        activeAdSpots,
      }

      // Send to radio members/users
      for (const member of radio.members) {
        if (member.user.email) {
          await EmailService.sendWeeklyAudienceReport(
            isTest ? `test-dev-${member.user.email}` : member.user.email,
            reportStats
          )
        }
      }

      // 2. Generate and send ads reports to advertisers
      for (const spot of radio.adSpots) {
        if (spot.advertiser && spot.advertiser.email) {
          const completionRate =
            spot.totalPlays > 0
              ? ((spot.completedPlays / spot.totalPlays) * 100).toFixed(1)
              : '0'

          await EmailService.sendAdvertiserReport(
            isTest ? `test-dev-${spot.advertiser.email}` : spot.advertiser.email,
            {
              advertiserName: spot.advertiser.name,
              campaignName: spot.name,
              durationSec: spot.durationSec,
              totalPlays: spot.totalPlays,
              completionRate: `${completionRate}%`,
              estimatedReach: spot.totalPlays * 10,
            }
          )
        }
      }
    }

    console.log(`✅ Weekly reports compiled and saved to runtime/emails/. [Test Mode: ${isTest}]`)
  },
}
