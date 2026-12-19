import { prisma } from '../utils/prisma'
import { Track } from '@prisma/client'

interface PlaylistRules {
  genres?: string[]
  moods?: string[]
  bpmMin?: number
  bpmMax?: number
  energyMin?: number
  energyMax?: number
  avoidRecentMinutes?: number
}

export const PlaylistCompiler = {
  /**
   * Compiles a list of tracks for a playlist using its smart rules
   */
  compileSmartPlaylist: async (playlistId: string): Promise<Track[]> => {
    const playlist = await prisma.playlist.findUnique({
      where: { id: playlistId },
      include: { tracks: { include: { track: true } } },
    })

    if (!playlist) {
      throw new Error('Playlist não encontrada.')
    }

    // If no rules are set, return static tracks associated with the playlist
    if (!playlist.rules) {
      return playlist.tracks.map((pt) => pt.track)
    }

    let rules: PlaylistRules = {}
    try {
      rules = typeof playlist.rules === 'string' ? JSON.parse(playlist.rules) : playlist.rules
    } catch (e) {
      console.error('Failed to parse playlist rules, falling back to static tracks:', e)
      return playlist.tracks.map((pt) => pt.track)
    }

    // Build the query options dynamically
    const whereClause: any = {
      radioId: playlist.radioId,
      isActive: true,
    }

    if (rules.genres && rules.genres.length > 0) {
      whereClause.genre = { in: rules.genres }
    }

    if (rules.moods && rules.moods.length > 0) {
      whereClause.mood = { in: rules.moods }
    }

    if (rules.bpmMin !== undefined || rules.bpmMax !== undefined) {
      whereClause.bpm = {}
      if (rules.bpmMin !== undefined) whereClause.bpm.gte = rules.bpmMin
      if (rules.bpmMax !== undefined) whereClause.bpm.lte = rules.bpmMax
    }

    if (rules.energyMin !== undefined || rules.energyMax !== undefined) {
      whereClause.energy = {}
      if (rules.energyMin !== undefined) whereClause.energy.gte = rules.energyMin
      if (rules.energyMax !== undefined) whereClause.energy.lte = rules.energyMax
    }

    // Fetch candidate tracks matching rule criteria
    let candidates = await prisma.track.findMany({
      where: whereClause,
    })

    if (candidates.length === 0) {
      // Fallback: If no tracks match smart filters, return static tracks
      return playlist.tracks.map((pt) => pt.track)
    }

    // Apply "avoid recent tracks" history filter if configured
    if (rules.avoidRecentMinutes && rules.avoidRecentMinutes > 0) {
      const cutoffTime = new Date(Date.now() - rules.avoidRecentMinutes * 60 * 1000)
      
      const recentlyPlayed = await prisma.playHistory.findMany({
        where: {
          radioId: playlist.radioId,
          playedAt: { gte: cutoffTime },
        },
        select: { trackId: true },
      })

      const recentlyPlayedIds = new Set(
        recentlyPlayed.map((history) => history.trackId).filter(Boolean)
      )

      const filteredCandidates = candidates.filter((track) => !recentlyPlayedIds.has(track.id))
      
      // If we have remaining candidates, use them; otherwise, relax the history condition to avoid silence
      if (filteredCandidates.length > 0) {
        candidates = filteredCandidates
      }
    }

    // Shuffle results to make the smart programming dynamic
    return candidates.sort(() => Math.random() - 0.5)
  },
}
