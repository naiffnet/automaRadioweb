/**
 * Domain types shared across the RadioHub platform contracts.
 */

export type PlaybackState = 'IDLE' | 'PLAYING' | 'PAUSED' | 'STOPPED' | 'BUFFERING' | 'ERROR'

export type MediaCategory =
  | 'MUSIC'
  | 'JINGLE'
  | 'AD_SPOT'
  | 'VOICE_OVER'
  | 'NEWS'
  | 'WEATHER'
  | 'TIME_ANNOUNCEMENT'
  | 'STATION_ID'

export interface AudioMarkers {
  cueInMs?: number
  cueOutMs?: number
  introMs?: number
  outroMs?: number
  hookStartMs?: number
  hookEndMs?: number
}

export interface LoudnessProfile {
  integratedLufs: number     // EBU R128 target: -14 to -23 LUFS
  truePeakDbfs: number       // Max true peak (dBFS)
  lra: number                // Loudness range (LU)
}

export interface VuMeterLevels {
  leftPeak: number           // 0.0 to 1.0 (or -60dB to 0dB)
  rightPeak: number
  leftRms: number
  rightRms: number
  timestamp: string
}

export interface NowPlayingTrack {
  trackId: string
  title: string
  artist: string
  album?: string
  durationMs: number
  category: MediaCategory
  fileUrl: string
  coverUrl?: string
  waveformUrl?: string
  loudness?: LoudnessProfile
  markers?: AudioMarkers
  startedAt: string
}

export type AgentType = 'CLOUD_HEADLESS' | 'STUDIO_EDGE' | 'SIMULATOR'
export type AgentStatus = 'ONLINE' | 'OFFLINE' | 'DEGRADED' | 'DISCONNECTED'

export interface AgentInfo {
  agentId: string
  stationId: string
  type: AgentType
  status: AgentStatus
  version: string
  uptimeSec: number
  cpuPercent: number
  memoryMb: number
  outputLatencyMs: number
  isOfflineBufferActive: boolean
  lastHeartbeat: string
}
