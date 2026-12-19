/**
 * Daily Log Generator Service (P3-5 / D-1..D-3)
 *
 * Generates a 24-hour broadcast log from station Clocks (`Clock`/`ClockSlot`),
 * Track categories (A/B/C, MUSIC, JINGLE, AD_SPOT, etc.), and artist/title
 * separation rules.
 */

export interface GeneratorTrack {
  id: string
  title: string
  artist: string
  category: string
  genre?: string | null
  duration: number
  fileUrl: string
  cueInMs?: number
  cueOutMs?: number | null
  introMs?: number
  outroMs?: number
}

export interface GeneratorClockSlot {
  minuteOffset: number
  durationSec: number
  category: string
  criteria?: string | null
  priority?: number
  isExactTiming?: boolean
}

export interface GeneratorClock {
  id: string
  name: string
  durationMin: number
  slots: GeneratorClockSlot[]
}

export interface SeparationConfig {
  artistSeparationMin: number
  titleSeparationMin: number
}

export interface GeneratedLogItem {
  id: string
  hour: number
  scheduledTimeSec: number
  scheduledTime: string
  isExactTiming: boolean
  timingMode: 'hard' | 'soft' | 'normal'
  category: string
  trackId: string | null
  title: string
  artist: string
  durationSec: number
  fileUrl: string
  cueInMs: number
  cueOutMs: number | null
  introMs: number
  outroMs: number
}

export interface GeneratedDailyLog {
  radioId: string
  date: string
  generatedAt: string
  separation: SeparationConfig
  items: GeneratedLogItem[]
}

function formatHHMMSS(totalSec: number): string {
  const s = Math.max(0, Math.floor(totalSec))
  const h = Math.floor(s / 3600) % 24
  const m = Math.floor((s % 3600) / 60)
  const sec = s % 60
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(sec).padStart(2, '0')}`
}

export function generateDailyLog(params: {
  radioId: string
  date: string
  clocks: GeneratorClock[]
  tracks: GeneratorTrack[]
  separation?: Partial<SeparationConfig>
  seed?: number
}): GeneratedDailyLog {
  const separation: SeparationConfig = {
    artistSeparationMin: params.separation?.artistSeparationMin ?? 60,
    titleSeparationMin: params.separation?.titleSeparationMin ?? 180,
  }

  const artistSepSec = separation.artistSeparationMin * 60
  const titleSepSec = separation.titleSeparationMin * 60

  // Deterministic PRNG if seed provided
  let rngState = params.seed ?? 123456789
  const nextRand = () => {
    rngState = (rngState * 1664525 + 1013904223) >>> 0
    return rngState / 0x100000000
  }

  // Group tracks by uppercase category
  const byCategory = new Map<string, GeneratorTrack[]>()
  for (const t of params.tracks) {
    const cat = (t.category || 'MUSIC').toUpperCase()
    const list = byCategory.get(cat) ?? []
    list.push(t)
    byCategory.set(cat, list)
  }

  const lastArtistPlay = new Map<string, number>()
  const lastTitlePlay = new Map<string, number>()

  const pickTrack = (category: string, nowSec: number, criteriaRaw?: string | null): GeneratorTrack | null => {
    const cat = (category || 'MUSIC').toUpperCase()
    let pool = byCategory.get(cat) ?? params.tracks
    if (!pool.length) return null

    // Optional genre filter from JSON criteria
    if (criteriaRaw) {
      try {
        const crit = JSON.parse(criteriaRaw)
        if (crit.genre) {
          const g = String(crit.genre).toLowerCase()
          const filtered = pool.filter((t) => (t.genre || '').toLowerCase() === g)
          if (filtered.length) pool = filtered
        }
      } catch {
        // ignore invalid JSON criteria
      }
    }

    const isImaging = cat === 'JINGLE' || cat === 'STATION_ID' || cat === 'TIME_ANNOUNCEMENT'
    const effArtistSep = isImaging ? 0 : artistSepSec
    const effTitleSep = isImaging ? 300 : titleSepSec

    const eligible = pool.filter((t) => {
      const aKey = (t.artist || '').trim().toLowerCase()
      const tKey = (t.title || '').trim().toLowerCase()
      if (aKey && effArtistSep > 0) {
        const prev = lastArtistPlay.get(aKey)
        if (prev !== undefined && nowSec - prev < effArtistSep) return false
      }
      if (tKey && effTitleSep > 0) {
        const prev = lastTitlePlay.get(tKey)
        if (prev !== undefined && nowSec - prev < effTitleSep) return false
      }
      return true
    })

    if (eligible.length > 0) {
      const idx = Math.floor(nextRand() * eligible.length)
      return eligible[idx]
    }

    // Fallback: least recently played track in pool
    let best = pool[0]
    let oldest = Infinity
    for (const t of pool) {
      const tKey = (t.title || '').trim().toLowerCase()
      const prev = lastTitlePlay.get(tKey) ?? -Infinity
      if (prev < oldest) {
        oldest = prev
        best = t
      }
    }
    return best
  }

  const items: GeneratedLogItem[] = []
  let seq = 0

  for (let hour = 0; hour < 24; hour++) {
    const hourStartSec = hour * 3600
    const hourEndSec = (hour + 1) * 3600
    const clock = params.clocks.length > 0 ? params.clocks[hour % params.clocks.length] : null

    if (clock && clock.slots.length > 0) {
      const sortedSlots = [...clock.slots].sort((a, b) => a.minuteOffset - b.minuteOffset)
      for (const slot of sortedSlots) {
        const scheduledSec = hourStartSec + slot.minuteOffset * 60
        const track = pickTrack(slot.category, scheduledSec, slot.criteria)
        if (!track) continue

        const dur = Math.max(1, track.duration || slot.durationSec || 180)
        seq += 1
        items.push({
          id: `${params.date}-h${hour}-s${seq}`,
          hour,
          scheduledTimeSec: scheduledSec,
          scheduledTime: formatHHMMSS(scheduledSec),
          isExactTiming: Boolean(slot.isExactTiming),
          timingMode: slot.isExactTiming ? 'hard' : 'normal',
          category: (track.category || slot.category).toUpperCase(),
          trackId: track.id,
          title: track.title,
          artist: track.artist,
          durationSec: dur,
          fileUrl: track.fileUrl,
          cueInMs: track.cueInMs ?? 0,
          cueOutMs: track.cueOutMs ?? null,
          introMs: track.introMs ?? 0,
          outroMs: track.outroMs ?? 0,
        })

        const aKey = (track.artist || '').trim().toLowerCase()
        const tKey = (track.title || '').trim().toLowerCase()
        if (aKey && track.category.toUpperCase() === 'MUSIC') lastArtistPlay.set(aKey, scheduledSec)
        if (tKey) lastTitlePlay.set(tKey, scheduledSec)
      }
    } else {
      // No clocks configured: fill the hour with MUSIC rotation
      let cursor = hourStartSec
      while (cursor < hourEndSec && params.tracks.length > 0) {
        const track = pickTrack('MUSIC', cursor)
        if (!track) break
        const dur = Math.max(1, track.duration || 180)
        seq += 1
        items.push({
          id: `${params.date}-h${hour}-s${seq}`,
          hour,
          scheduledTimeSec: cursor,
          scheduledTime: formatHHMMSS(cursor),
          isExactTiming: false,
          timingMode: 'normal',
          category: (track.category || 'MUSIC').toUpperCase(),
          trackId: track.id,
          title: track.title,
          artist: track.artist,
          durationSec: dur,
          fileUrl: track.fileUrl,
          cueInMs: track.cueInMs ?? 0,
          cueOutMs: track.cueOutMs ?? null,
          introMs: track.introMs ?? 0,
          outroMs: track.outroMs ?? 0,
        })
        const aKey = (track.artist || '').trim().toLowerCase()
        const tKey = (track.title || '').trim().toLowerCase()
        if (aKey) lastArtistPlay.set(aKey, cursor)
        if (tKey) lastTitlePlay.set(tKey, cursor)
        cursor += dur
      }
    }
  }

  return {
    radioId: params.radioId,
    date: params.date,
    generatedAt: new Date().toISOString(),
    separation,
    items,
  }
}
