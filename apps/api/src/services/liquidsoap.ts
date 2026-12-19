import { runtimePath } from '../config/security'
import fs from 'fs'
import path from 'path'
import { spawn, ChildProcess } from 'child_process'
import { prisma } from '../utils/prisma'
import { PlaylistCompiler } from './playlist-compiler'
import { WebhookDispatcher } from './webhook-dispatcher'
import { decryptSecret } from '../utils/crypto'

interface ProcessInfo {
  status: 'running' | 'stopped' | 'failed'
  isSimulated: boolean
  process?: ChildProcess
  pid?: number
  logs: string[]
  intervalId?: NodeJS.Timeout
}

const activeProcesses = new Map<string, ProcessInfo>()

const LIQ_DIR = runtimePath('liquidsoap')

/**
 * Checks if liquidsoap is installed in the system PATH
 */
async function isLiquidsoapInstalled(): Promise<boolean> {
  return new Promise((resolve) => {
    const check = spawn('liquidsoap', ['--version'])
    check.on('error', () => resolve(false))
    check.on('close', (code) => resolve(code === 0))
  })
}

/**
 * Generate liquidsoap configuration and track text lists
 */
/**
 * Escapes a value for use inside a double-quoted Liquidsoap string literal.
 * Strips control characters (newlines would break out of the literal/comment),
 * escapes backslash and quote, and neutralizes #{...} string interpolation.
 */
export function liqString(value: string | null | undefined): string {
  return String(value ?? '')
    .replace(/[\u0000-\u001f\u007f]/g, ' ')
    .replace(/\\/g, '\\\\')
    .replace(/"/g, '\\"')
    .replace(/#\{/g, '# {')
}

/** Safe text for a # comment line: single line, no control characters. */
function liqComment(value: string | null | undefined): string {
  return String(value ?? '').replace(/[\u0000-\u001f\u007f]/g, ' ').slice(0, 120)
}

async function generateLiquidsoapConfig(radioId: string): Promise<{ liqPath: string; isSimulated: boolean; env: Record<string, string> }> {
  const env: Record<string, string> = {}
  const radio = await prisma.radio.findUnique({ where: { id: radioId } })
  if (!radio) throw new Error('Radio not found')

  const playlists = await prisma.playlist.findMany({
    where: { radioId },
    include: { tracks: { include: { track: true } } },
  })

  const ads = await prisma.adSpot.findMany({
    where: { radioId, isActive: true },
  })

  // Create text list files for liquidsoap playlists
  const playlistConfigLines: string[] = []
  
  for (const playlist of playlists) {
    let filePaths: string[] = []

    if (playlist.rules) {
      const compiledTracks = await PlaylistCompiler.compileSmartPlaylist(playlist.id)
      filePaths = compiledTracks
        .map((track) => {
          const relativePath = track.fileUrl.startsWith('/')
            ? track.fileUrl.substring(1)
            : track.fileUrl
          return path.resolve(process.cwd(), relativePath)
        })
        .filter((p) => fs.existsSync(p))
    } else {
      filePaths = playlist.tracks
        .map((pt) => {
          const relativePath = pt.track.fileUrl.startsWith('/')
            ? pt.track.fileUrl.substring(1)
            : pt.track.fileUrl
          return path.resolve(process.cwd(), relativePath)
        })
        .filter((p) => fs.existsSync(p))
    }

    const txtPath = path.join(LIQ_DIR, `radio_${radioId}_playlist_${playlist.id}.txt`)
    fs.writeFileSync(txtPath, filePaths.join('\n'), 'utf-8')
    
    playlistConfigLines.push(
      `playlist_${playlist.id} = playlist(mode="random", reload_mode="watch", "${txtPath.replace(/\\/g, '/')}")`
    )
  }

  // Fallback track list (all active tracks)
  const allTracks = await prisma.track.findMany({
    where: { radioId, isActive: true },
  })
  const fallbackPaths = allTracks
    .map((t) => {
      const relativePath = t.fileUrl.startsWith('/') ? t.fileUrl.substring(1) : t.fileUrl
      return path.resolve(process.cwd(), relativePath)
    })
    .filter((p) => fs.existsSync(p))

  const fallbackTxtPath = path.join(LIQ_DIR, `radio_${radioId}_fallback.txt`)
  fs.writeFileSync(fallbackTxtPath, fallbackPaths.join('\n'), 'utf-8')

  // Generate ads list file
  const adsPaths = ads
    .map((ad) => {
      const relativePath = ad.audioUrl.startsWith('/') ? ad.audioUrl.substring(1) : ad.audioUrl
      return path.resolve(process.cwd(), relativePath)
    })
    .filter((p) => fs.existsSync(p))

  const adsTxtPath = path.join(LIQ_DIR, `radio_${radioId}_ads.txt`)
  fs.writeFileSync(adsTxtPath, adsPaths.join('\n'), 'utf-8')

  // Compile Liquidsoap Script DSL
  const scriptLines: string[] = [
    `# Dynamic Liquidsoap Configuration for ${liqComment(radio.name)}`,
    `set("log.file.path", "${path.join(LIQ_DIR, `radio_${radioId}.log`).replace(/\\/g, '/')}")`,
    `set("log.stdout", true)`,
    `set("log.level", 3)`,
    '',
    `# Playlists`,
    ...playlistConfigLines,
    `fallback_playlist = playlist(mode="random", reload_mode="watch", "${fallbackTxtPath.replace(/\\/g, '/')}")`,
    `ads_playlist = playlist(mode="random", reload_mode="watch", "${adsTxtPath.replace(/\\/g, '/')}")`,
    '',
    `# Automation Logic`,
    playlistConfigLines.length > 0
      ? `radio = random(weights=[${playlistConfigLines.map(() => '1').join(', ')}], [${playlists.map((p) => `playlist_${p.id}`).join(', ')}])`
      : `radio = fallback_playlist`,
    '',
    `# Mix in ads (e.g. play one ad spot every 15 minutes)`,
    `radio = delay(900.0, ads_playlist, radio)`,
    '',
    `# Silence Detection & Fallback`,
    `radio = strip_blank(max_blank=5.0, radio)`,
    `radio = fallback(track_sensitive=false, [radio, fallback_playlist])`,
    '',
    `# Crossfade`,
    `radio = crossfade(start_next=2.0, fade_in=1.5, fade_out=1.5, radio)`,
    '',
  ]

  // Add Icecast output if stream settings are configured
  if (radio.streamHost && radio.streamMount && radio.streamPassword) {
    // The password is NEVER written to disk: it is passed to the Liquidsoap
    // process through an environment variable and read with environment.get().
    env.RADIOHUB_ICECAST_PASSWORD = decryptSecret(radio.streamPassword) || ''
    const safeHost = liqString(radio.streamHost)
    const safeMount = liqString(radio.streamMount)
    const safeName = liqString(radio.name)
    const safeDesc = liqString(radio.description)
    const bitrate = Number(radio.streamBitrate) || 128
    const port = Number(radio.streamPort) || 8000

    scriptLines.push(
      `# Icecast Output`,
      `output.icecast(`,
      `  %mp3(bitrate=${bitrate}),`,
      `  host="${safeHost}",`,
      `  port=${port},`,
      `  mount="${safeMount}",`,
      `  password=environment.get("RADIOHUB_ICECAST_PASSWORD"),`,
      `  name="${safeName}",`,
      `  description="${safeDesc}",`,
      `  radio`,
      `)`
    )
  } else {
    scriptLines.push(
      `# Dummy Output (local simulation/testing)`,
      `output.dummy(radio)`
    )
  }

  const liqPath = path.join(LIQ_DIR, `radio_${radioId}.liq`)
  fs.writeFileSync(liqPath, scriptLines.join('\n'), 'utf-8')

  const hasRealLiquidsoap = await isLiquidsoapInstalled()

  return {
    liqPath,
    isSimulated: !hasRealLiquidsoap,
    env,
  }
}

export const LiquidsoapService = {
  /**
   * Start the Liquidsoap automation process or simulator
   */
  start: async (radioId: string) => {
    const existing = activeProcesses.get(radioId)
    if (existing && existing.status === 'running') {
      return existing
    }

    const { liqPath, isSimulated, env } = await generateLiquidsoapConfig(radioId)
    const logs: string[] = [`[SYSTEM] Starting Liquidsoap engine... (Mode: ${isSimulated ? 'SIMULATED' : 'REAL'})`]

    const processInfo: ProcessInfo = {
      status: 'running',
      isSimulated,
      logs,
    }

    if (isSimulated) {
      // Simulate Liquidsoap process logs and behavior in interval
      const tracks = await prisma.track.findMany({ where: { radioId, isActive: true } })
      const ads = await prisma.adSpot.findMany({ where: { radioId, isActive: true } })

      let counter = 0
      const intervalId = setInterval(() => {
        const time = new Date().toLocaleTimeString('pt-BR')
        counter++

        if (counter % 4 === 0 && ads.length > 0) {
          const ad = ads[Math.floor(Math.random() * ads.length)]
          const logMsg = `[${time}] [ads_playlist:3] Playing publicitary spot: "${ad.name}" (${ad.durationSec}s) from Advertiser`
          logs.push(logMsg)
          
          // Increment ad play counts
          prisma.adSpot.update({
            where: { id: ad.id },
            data: { totalPlays: { increment: 1 }, completedPlays: { increment: 1 } }
          }).catch(err => console.error('Error auto-updating ad play count:', err))

          // Dispatch Webhook Event
          WebhookDispatcher.dispatch(radioId, 'ad.played', { adId: ad.id, name: ad.name, durationSec: ad.durationSec }).catch(() => {})
        } else if (tracks.length > 0) {
          const track = tracks[Math.floor(Math.random() * tracks.length)]
          const logMsg = `[${time}] [source:3] Now playing: "${track.artist} - ${track.title}" (${track.duration}s)`
          logs.push(logMsg)
          
          // Increment track play count in DB
          prisma.track.update({
            where: { id: track.id },
            data: { playCount: { increment: 1 } }
          }).catch(() => {})

          // Add to play history
          prisma.playHistory.create({
            data: { radioId, trackId: track.id, source: 'playlist', durationSec: track.duration }
          }).catch(() => {})

          // Dispatch Webhook Event
          WebhookDispatcher.dispatch(radioId, 'track.started', { trackId: track.id, artist: track.artist, title: track.title, duration: track.duration }).catch(() => {})
        } else {
          logs.push(`[${time}] [silence_detector:2] Silence detected! Injecting silence-fallback track.`)
        }

        // Limit log array size to avoid memory overflow
        if (logs.length > 200) logs.shift()
      }, 5000)

      processInfo.intervalId = intervalId
    } else {
      // Spawn real Liquidsoap process
      const child = spawn('liquidsoap', [liqPath], { env: { ...process.env, ...env } })
      processInfo.process = child
      processInfo.pid = child.pid

      child.stdout?.on('data', (data) => {
        const text = data.toString().trim()
        logs.push(text)
        if (logs.length > 200) logs.shift()
      })

      child.stderr?.on('data', (data) => {
        const text = data.toString().trim()
        logs.push(`[ERROR] ${text}`)
        if (logs.length > 200) logs.shift()
      })

      child.on('close', (code) => {
        logs.push(`[SYSTEM] Liquidsoap exited with code ${code}`)
        processInfo.status = 'stopped'
      })
    }

    activeProcesses.set(radioId, processInfo)
    return processInfo
  },

  /**
   * Stop the Liquidsoap process or simulator
   */
  stop: (radioId: string) => {
    const info = activeProcesses.get(radioId)
    if (!info) return { status: 'stopped' }

    if (info.isSimulated && info.intervalId) {
      clearInterval(info.intervalId)
    } else if (info.process) {
      info.process.kill()
    }

    info.status = 'stopped'
    info.logs.push('[SYSTEM] Liquidsoap engine stopped by administrator.')
    activeProcesses.set(radioId, {
      ...info,
      intervalId: undefined,
      process: undefined,
      pid: undefined
    })

    return info
  },

  /**
   * Reload the Liquidsoap process (stop and start)
   */
  reload: async (radioId: string) => {
    LiquidsoapService.stop(radioId)
    return LiquidsoapService.start(radioId)
  },

  /**
   * Get the status of the process
   */
  getStatus: (radioId: string) => {
    const info = activeProcesses.get(radioId)
    if (!info) {
      return {
        status: 'stopped' as const,
        isSimulated: false,
        logs: ['[SYSTEM] Engine is currently offline.'],
      }
    }
    return {
      status: info.status,
      isSimulated: info.isSimulated,
      pid: info.pid,
      logs: info.logs,
    }
  },
}
