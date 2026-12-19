/**
 * Playout Commands: Control plane -> Playout Agent (Cloud or Edge).
 * Standardized across NATS JetStream (station.{id}.cmd.*), Socket.IO and Webhook.
 */

import { MediaCategory, NowPlayingTrack } from './models'

export interface BaseCommand {
  id: string
  stationId: string
  timestamp: string
  correlationId?: string
}

export interface PlayCommand extends BaseCommand {
  type: 'cmd.playback.play'
  trackId?: string
  track?: NowPlayingTrack
  fadeMs?: number
}

export interface PauseCommand extends BaseCommand {
  type: 'cmd.playback.pause'
  fadeMs?: number
}

export interface ResumeCommand extends BaseCommand {
  type: 'cmd.playback.resume'
  fadeMs?: number
}

export interface StopCommand extends BaseCommand {
  type: 'cmd.playback.stop'
  fadeMs?: number
}

export interface NextCommand extends BaseCommand {
  type: 'cmd.playback.next'
  fadeMs?: number
}

export interface PreviousCommand extends BaseCommand {
  type: 'cmd.playback.previous'
}

export interface SeekCommand extends BaseCommand {
  type: 'cmd.playback.seek'
  positionMs: number
}

export interface SetVolumeCommand extends BaseCommand {
  type: 'cmd.audio.volume'
  master?: number // 0.0 to 1.0
  music?: number
  overlay?: number
}

export interface PlayOverlayCommand extends BaseCommand {
  type: 'cmd.audio.play_overlay'
  overlayId: string
  fileUrl: string
  category: MediaCategory
  duckMusic?: boolean
  duckLevel?: number // e.g. 0.2 (lowers music to 20%)
  duckFadeInMs?: number
  duckFadeOutMs?: number
}

export interface StopOverlayCommand extends BaseCommand {
  type: 'cmd.audio.stop_overlay'
  overlayId: string
}

export interface LoadPlaylistCommand extends BaseCommand {
  type: 'cmd.queue.load_playlist'
  playlistId: string
  tracks: NowPlayingTrack[]
  append?: boolean
  playImmediately?: boolean
}

export interface InsertQueueCommand extends BaseCommand {
  type: 'cmd.queue.insert'
  position: 'NEXT' | 'END' | number
  tracks: NowPlayingTrack[]
}

export interface ClearQueueCommand extends BaseCommand {
  type: 'cmd.queue.clear'
}

export interface ReloadConfigCommand extends BaseCommand {
  type: 'cmd.system.reload_config'
  streamUrl?: string
  streamMount?: string
}

export type PlayoutCommand =
  | PlayCommand
  | PauseCommand
  | ResumeCommand
  | StopCommand
  | NextCommand
  | PreviousCommand
  | SeekCommand
  | SetVolumeCommand
  | PlayOverlayCommand
  | StopOverlayCommand
  | LoadPlaylistCommand
  | InsertQueueCommand
  | ClearQueueCommand
  | ReloadConfigCommand
