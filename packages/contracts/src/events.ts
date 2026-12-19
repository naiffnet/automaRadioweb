/**
 * Playout Events: Playout Agent (Cloud or Edge) -> Control plane (Dashboard / Listeners).
 * Standardized across NATS JetStream (station.{id}.evt.*), Socket.IO, Webhook and Bus.
 */

import {
  AgentInfo,
  MediaCategory,
  NowPlayingTrack,
  PlaybackState,
  VuMeterLevels,
} from './models'

export interface BaseEvent {
  id: string
  stationId: string
  timestamp: string
  correlationId?: string
}

export interface PlaybackStateChangedEvent extends BaseEvent {
  type: 'evt.playback.state_changed'
  state: PlaybackState
  previousState: PlaybackState
  positionMs: number
  durationMs: number
}

export interface TrackStartedEvent extends BaseEvent {
  type: 'evt.playback.track_started'
  track: NowPlayingTrack
  source: 'AUTO_DJ' | 'MANUAL' | 'CLOCK' | 'OVERLAY' | 'FALLBACK'
}

export interface TrackEndedEvent extends BaseEvent {
  type: 'evt.playback.track_ended'
  trackId: string
  durationPlayedMs: number
  reason: 'COMPLETED' | 'SKIPPED' | 'STOPPED' | 'ERROR'
}

export interface PositionChangedEvent extends BaseEvent {
  type: 'evt.playback.position_changed'
  trackId: string
  positionMs: number
  durationMs: number
}

export interface LevelsUpdatedEvent extends BaseEvent {
  type: 'evt.audio.levels'
  levels: VuMeterLevels
}

export interface OverlayStartedEvent extends BaseEvent {
  type: 'evt.audio.overlay_started'
  overlayId: string
  category: MediaCategory
  durationMs: number
}

export interface OverlayEndedEvent extends BaseEvent {
  type: 'evt.audio.overlay_ended'
  overlayId: string
  durationPlayedMs: number
}

export interface AsRunLogEvent extends BaseEvent {
  type: 'evt.broadcast.as_run'
  trackId: string
  assetType: MediaCategory
  title: string
  artist: string
  album?: string
  startedAt: string
  endedAt: string
  durationSec: number
  advertiserId?: string
  programId?: string
  source: string
  isReconciliationOk: boolean
}

export interface AgentHeartbeatEvent extends BaseEvent {
  type: 'evt.agent.heartbeat'
  agent: AgentInfo
}

export interface AgentErrorEvent extends BaseEvent {
  type: 'evt.agent.error'
  code: string
  message: string
  stack?: string
  fatal: boolean
}

export type PlayoutEvent =
  | PlaybackStateChangedEvent
  | TrackStartedEvent
  | TrackEndedEvent
  | PositionChangedEvent
  | LevelsUpdatedEvent
  | OverlayStartedEvent
  | OverlayEndedEvent
  | AsRunLogEvent
  | AgentHeartbeatEvent
  | AgentErrorEvent
