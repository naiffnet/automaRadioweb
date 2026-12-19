'use client'

import { useState, useEffect, useRef, useCallback } from 'react'
import { useAuth } from './use-auth'

export type ConnectionStatus = 'connected' | 'connecting' | 'disconnected' | 'reconnecting'

export interface VuMeterState {
  leftPeak: number   // 0.0 to 1.0
  rightPeak: number
  leftRms: number
  rightRms: number
}

export interface NowPlayingTrack {
  trackId: string
  title: string
  artist: string
  album?: string
  durationMs: number
  positionMs: number
  category: string
  fileUrl?: string
  coverUrl?: string
  cueInMs?: number
  cueOutMs?: number
  introMs?: number
  outroMs?: number
}

export function useRealtimeStudio() {
  const { activeRadio } = useAuth()
  const [connectionStatus, setConnectionStatus] = useState<ConnectionStatus>('disconnected')
  const [playbackState, setPlaybackState] = useState<'IDLE' | 'PLAYING' | 'PAUSED' | 'STOPPED'>('STOPPED')
  const [nowPlaying, setNowPlaying] = useState<NowPlayingTrack | null>(null)
  const [vuLevels, setVuLevels] = useState<VuMeterState>({
    leftPeak: 0,
    rightPeak: 0,
    leftRms: 0,
    rightRms: 0,
  })
  const [isLocutorActive, setIsLocutorActive] = useState(false)
  const [activeOverlays, setActiveOverlays] = useState<string[]>([])

  const wsRef = useRef<WebSocket | null>(null)
  const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null)
  const animFrameRef = useRef<number | null>(null)
  const lastRealLevelsAtRef = useRef<number>(0)

  // Determine WS URL
  const getWsUrl = useCallback(() => {
    const radioId = activeRadio?.id || 'demo-station'
    const token = typeof window !== 'undefined' ? localStorage.getItem('radiohub_token') || '' : ''
    
    // Default to port 3001 (backend API server)
    const protocol = typeof window !== 'undefined' && window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const host = typeof window !== 'undefined' ? window.location.hostname : 'localhost'
    const port = process.env.NEXT_PUBLIC_WS_PORT || '3001'

    return `${protocol}//${host}:${port}/api/v1/realtime/ws?radioId=${radioId}&token=${token}&role=STUDIO`
  }, [activeRadio?.id])

  // Connect WebSocket
  useEffect(() => {
    let isMounted = true

    function connect() {
      if (!isMounted) return
      setConnectionStatus('connecting')

      try {
        const url = getWsUrl()
        const ws = new WebSocket(url)
        wsRef.current = ws

        ws.onopen = () => {
          if (!isMounted) return
          setConnectionStatus('connected')
          console.log('[RealtimeStudio] Connected to RadioHub Gateway')
        }

        ws.onmessage = (event) => {
          if (!isMounted) return
          try {
            const data = JSON.parse(event.data)
            handleIncomingEvent(data)
          } catch (e) {
            console.error('[RealtimeStudio] Parse error:', e)
          }
        }

        ws.onclose = () => {
          if (!isMounted) return
          setConnectionStatus('disconnected')
          console.log('[RealtimeStudio] WebSocket closed. Reconnecting in 3s...')
          reconnectTimeoutRef.current = setTimeout(connect, 3000)
        }

        ws.onerror = (err) => {
          console.warn('[RealtimeStudio] Gateway connection failed, falling back to local studio simulation mode.')
          ws.close()
        }
      } catch (err) {
        console.warn('[RealtimeStudio] Connection attempt failed:', err)
        reconnectTimeoutRef.current = setTimeout(connect, 5000)
      }
    }

    connect()

    return () => {
      isMounted = false
      if (reconnectTimeoutRef.current) clearTimeout(reconnectTimeoutRef.current)
      if (wsRef.current) {
        wsRef.current.close()
        wsRef.current = null
      }
    }
  }, [getWsUrl])

  // Handle gateway events
  const handleIncomingEvent = (event: any) => {
    switch (event.type) {
      case 'evt.playback.state_changed':
        setPlaybackState(event.state)
        break

      case 'evt.playback.track_started':
        setPlaybackState('PLAYING')
        setNowPlaying({
          trackId: event.track?.trackId || 'trk-live',
          title: event.track?.title || 'Faixa ao Vivo',
          artist: event.track?.artist || 'Artista',
          album: event.track?.album,
          durationMs: event.track?.durationMs || 180000,
          positionMs: 0,
          category: event.track?.category || 'MUSIC',
          coverUrl: event.track?.coverUrl,
          cueInMs: event.track?.markers?.cueInMs,
          cueOutMs: event.track?.markers?.cueOutMs,
          introMs: event.track?.markers?.introMs,
          outroMs: event.track?.markers?.outroMs,
        })
        break

      case 'evt.playback.position_changed':
        setNowPlaying((prev) =>
          prev ? { ...prev, positionMs: event.positionMs } : null
        )
        break

      case 'evt.audio.levels':
        lastRealLevelsAtRef.current = Date.now()
        setVuLevels({
          leftPeak: Math.min(1.0, Math.max(0, event.levels?.leftPeak || 0)),
          rightPeak: Math.min(1.0, Math.max(0, event.levels?.rightPeak || 0)),
          leftRms: Math.min(1.0, Math.max(0, event.levels?.leftRms || 0)),
          rightRms: Math.min(1.0, Math.max(0, event.levels?.rightRms || 0)),
        })
        break

      case 'evt.audio.overlay_started':
        setActiveOverlays((prev) => [...prev, event.overlayId])
        break

      case 'evt.audio.overlay_ended':
        setActiveOverlays((prev) => prev.filter((id) => id !== event.overlayId))
        break

      case 'evt.playback.track_ended':
        if (event.reason === 'STOPPED') {
          setPlaybackState('STOPPED')
        }
        break
    }
  }

  // Simulated VU and position animation when playing in standalone mode
  useEffect(() => {
    if (playbackState !== 'PLAYING') {
      setVuLevels({ leftPeak: 0, rightPeak: 0, leftRms: 0, rightRms: 0 })
      return
    }

    let lastTick = Date.now()
    const tick = () => {
      const now = Date.now()
      const dt = now - lastTick
      lastTick = now

      // Advance position
      setNowPlaying((prev) => {
        if (!prev) return null
        const nextPos = Math.min(prev.durationMs, prev.positionMs + dt)
        return { ...prev, positionMs: nextPos }
      })

      // Real telemetry from the agent always wins: only simulate when no
      // evt.audio.levels arrived in the last second (standalone/demo mode).
      if (now - lastRealLevelsAtRef.current < 1000) {
        animFrameRef.current = requestAnimationFrame(tick)
        return
      }
      const baseLevel = isLocutorActive ? 0.35 : 0.85
      const noiseL = (Math.sin(now / 150) * 0.15) + (Math.random() * 0.1)
      const noiseR = (Math.cos(now / 170) * 0.15) + (Math.random() * 0.1)

      const lPeak = Math.min(1.0, Math.max(0.05, baseLevel + noiseL))
      const rPeak = Math.min(1.0, Math.max(0.05, baseLevel + noiseR))

      setVuLevels({
        leftPeak: lPeak,
        rightPeak: rPeak,
        leftRms: lPeak * 0.75,
        rightRms: rPeak * 0.75,
      })

      animFrameRef.current = requestAnimationFrame(tick)
    }

    animFrameRef.current = requestAnimationFrame(tick)

    return () => {
      if (animFrameRef.current) cancelAnimationFrame(animFrameRef.current)
    }
  }, [playbackState, isLocutorActive])

  // Send command to gateway
  const sendCommand = useCallback((command: any) => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(command))
    }
  }, [])

  // ── Public Control Methods ────────────────────────────────────────────────

  const play = useCallback(
    (track?: Partial<NowPlayingTrack>) => {
      const targetTrack = track || nowPlaying || {
        trackId: 'trk-default',
        title: 'Faixa do Sistema',
        artist: 'RadioHub Playout',
        durationMs: 215000,
        category: 'MUSIC',
      }

      setPlaybackState('PLAYING')
      setNowPlaying((prev) => ({
        trackId: targetTrack.trackId || 'trk-live',
        title: targetTrack.title || 'Faixa do Sistema',
        artist: targetTrack.artist || 'RadioHub',
        durationMs: targetTrack.durationMs || 215000,
        positionMs: prev && prev.trackId === targetTrack.trackId ? prev.positionMs : 0,
        category: targetTrack.category || 'MUSIC',
        cueInMs: targetTrack.cueInMs || 0,
        cueOutMs: targetTrack.cueOutMs || targetTrack.durationMs,
        introMs: targetTrack.introMs || 4000,
        outroMs: targetTrack.outroMs || 6000,
      }))

      sendCommand({
        id: `cmd_${Date.now()}`,
        stationId: activeRadio?.id || 'default',
        type: 'cmd.playback.play',
        track: targetTrack,
        fadeMs: 1500,
      })
    },
    [nowPlaying, sendCommand, activeRadio?.id]
  )

  const pause = useCallback(() => {
    setPlaybackState('PAUSED')
    sendCommand({
      id: `cmd_${Date.now()}`,
      stationId: activeRadio?.id || 'default',
      type: 'cmd.playback.pause',
      fadeMs: 1000,
    })
  }, [sendCommand, activeRadio?.id])

  const stop = useCallback(() => {
    setPlaybackState('STOPPED')
    setNowPlaying((prev) => (prev ? { ...prev, positionMs: 0 } : null))
    setVuLevels({ leftPeak: 0, rightPeak: 0, leftRms: 0, rightRms: 0 })
    sendCommand({
      id: `cmd_${Date.now()}`,
      stationId: activeRadio?.id || 'default',
      type: 'cmd.playback.stop',
      fadeMs: 1000,
    })
  }, [sendCommand, activeRadio?.id])

  const seek = useCallback(
    (positionMs: number) => {
      setNowPlaying((prev) => (prev ? { ...prev, positionMs } : null))
      sendCommand({
        id: `cmd_${Date.now()}`,
        stationId: activeRadio?.id || 'default',
        type: 'cmd.playback.seek',
        positionMs,
      })
    },
    [sendCommand, activeRadio?.id]
  )

  const setVolume = useCallback(
    (masterMultiplier: number) => {
      sendCommand({
        id: `cmd_${Date.now()}`,
        stationId: activeRadio?.id || 'default',
        type: 'cmd.audio.volume',
        master: masterMultiplier,
      })
    },
    [sendCommand, activeRadio?.id]
  )

  const triggerCartridge = useCallback(
    (slotNumber: number, fileUrl: string, name: string) => {
      const overlayId = `cartridge_slot_${slotNumber}`
      setActiveOverlays((prev) => [...prev, overlayId])

      sendCommand({
        id: `cmd_${Date.now()}`,
        stationId: activeRadio?.id || 'default',
        type: 'cmd.audio.play_overlay',
        overlayId,
        fileUrl,
        category: 'JINGLE',
        duckMusic: true,
        duckLevel: 0.30,
      })
    },
    [sendCommand, activeRadio?.id]
  )

  const stopCartridge = useCallback(
    (slotNumber: number) => {
      const overlayId = `cartridge_slot_${slotNumber}`
      setActiveOverlays((prev) => prev.filter((id) => id !== overlayId))

      sendCommand({
        id: `cmd_${Date.now()}`,
        stationId: activeRadio?.id || 'default',
        type: 'cmd.audio.stop_overlay',
        overlayId,
      })
    },
    [sendCommand, activeRadio?.id]
  )

  const toggleLocutor = useCallback(
    (active: boolean) => {
      setIsLocutorActive(active)
      sendCommand({
        id: `cmd_${Date.now()}`,
        stationId: activeRadio?.id || 'default',
        type: 'cmd.audio.volume',
        ducking: active ? 0.30 : 1.0,
      })
    },
    [sendCommand, activeRadio?.id]
  )

  return {
    connectionStatus,
    playbackState,
    isPlaying: playbackState === 'PLAYING',
    nowPlaying,
    vuLevels,
    isLocutorActive,
    activeOverlays,
    play,
    pause,
    stop,
    seek,
    setVolume,
    triggerCartridge,
    stopCartridge,
    toggleLocutor,
  }
}
