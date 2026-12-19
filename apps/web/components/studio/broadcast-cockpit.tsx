'use client'

import React, { useState, useEffect } from 'react'
import {
  useRealtimeStudio,
  NowPlayingTrack,
} from '@/hooks/use-realtime-studio'
import { VuMeter } from './vu-meter'
import { WaveformMarker } from './waveform-marker'
import { CartridgePad } from './cartridge-pad'
import { Button } from '@/components/ui/button'
import { Slider } from '@/components/ui/slider'
import { Badge } from '@/components/ui/badge'
import {
  Play,
  Pause,
  Square,
  SkipForward,
  SkipBack,
  Volume2,
  VolumeX,
  Mic,
  MicOff,
  Radio,
  Wifi,
  WifiOff,
  Clock,
  Layers,
  Sparkles,
} from 'lucide-react'

export function BroadcastCockpit() {
  const {
    connectionStatus,
    playbackState,
    isPlaying,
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
  } = useRealtimeStudio()

  const [masterVolume, setMasterVolume] = useState(85)
  const [isMuted, setIsMuted] = useState(false)
  const [clockTime, setClockTime] = useState<string>('')

  // Live broadcast clock
  useEffect(() => {
    const updateTime = () => {
      const now = new Date()
      setClockTime(
        now.toLocaleTimeString('pt-BR', {
          hour: '2-digit',
          minute: '2-digit',
          second: '2-digit',
          hour12: false,
        })
      )
    }
    updateTime()
    const interval = setInterval(updateTime, 1000)
    return () => clearInterval(interval)
  }, [])

  const handleVolumeChange = (values: number[]) => {
    const val = values[0]
    setMasterVolume(val)
    if (!isMuted) {
      setVolume(val / 100)
    }
  }

  const toggleMute = () => {
    if (isMuted) {
      setIsMuted(false)
      setVolume(masterVolume / 100)
    } else {
      setIsMuted(true)
      setVolume(0)
    }
  }

  const handleSetMarker = (type: 'cueIn' | 'intro' | 'outro' | 'cueOut', ms: number) => {
    console.log(`[Cockpit] Set marker ${type} at ${ms}ms`)
  }

  // Active track info or fallback demo
  const displayTrack: NowPlayingTrack = nowPlaying || {
    trackId: 'trk-demo',
    title: 'Sintonia RadioHub - Transmissão Principal',
    artist: 'RadioHub Audio Engine',
    album: 'Broadcast Master v2.0',
    durationMs: 240000,
    positionMs: 0,
    category: 'MUSIC',
    cueInMs: 500,
    cueOutMs: 238000,
    introMs: 8000,
    outroMs: 6000,
  }

  return (
    <div className="w-full flex flex-col gap-4">
      {/* ── Top Broadcast On-Air Status Bar ──────────────────────────────── */}
      <div className="w-full bg-zinc-950 border border-zinc-800 rounded-xl p-3 px-4 flex flex-wrap items-center justify-between gap-3 shadow-lg">
        <div className="flex items-center gap-3">
          {/* On Air Badge */}
          <div
            className={`flex items-center gap-2 px-3 py-1.5 rounded-lg font-mono font-black text-xs tracking-widest border transition-all ${
              isPlaying
                ? 'bg-red-600/20 text-red-400 border-red-500/50 shadow-[0_0_15px_rgba(239,68,68,0.4)] animate-pulse'
                : 'bg-zinc-900 text-zinc-500 border-zinc-800'
            }`}
          >
            <Radio className="w-4 h-4" />
            <span>{isPlaying ? 'ON AIR' : 'OFF AIR'}</span>
          </div>

          {/* Connection Status */}
          <div className="flex items-center gap-1.5 text-xs font-mono text-zinc-400 bg-zinc-900/80 px-2.5 py-1.5 rounded-lg border border-zinc-800">
            {connectionStatus === 'connected' ? (
              <>
                <Wifi className="w-3.5 h-3.5 text-emerald-400" />
                <span className="text-emerald-400 font-semibold">GATEWAY CONECTADO</span>
              </>
            ) : (
              <>
                <WifiOff className="w-3.5 h-3.5 text-amber-400" />
                <span className="text-amber-400 font-semibold">MODO ESTÚDIO LOCAL</span>
              </>
            )}
          </div>
        </div>

        {/* Center: Live Clock */}
        <div className="flex items-center gap-2 bg-zinc-900/90 px-4 py-1.5 rounded-lg border border-zinc-800/80 font-mono text-zinc-100 font-bold text-sm tracking-wider shadow-inner">
          <Clock className="w-4 h-4 text-blue-400" />
          <span>{clockTime || '00:00:00'}</span>
          <span className="text-[10px] text-zinc-500 font-normal ml-1">BRT</span>
        </div>

        {/* Right: Locutor / Mic Toggle with Auto-Ducking */}
        <div className="flex items-center gap-2">
          <Button
            size="sm"
            onClick={() => toggleLocutor(!isLocutorActive)}
            className={`font-mono text-xs font-bold transition-all ${
              isLocutorActive
                ? 'bg-amber-600 hover:bg-amber-500 text-white shadow-[0_0_15px_rgba(245,158,11,0.5)] border border-amber-400'
                : 'bg-zinc-800 hover:bg-zinc-700 text-zinc-300 border border-zinc-700'
            }`}
          >
            {isLocutorActive ? (
              <>
                <Mic className="w-4 h-4 mr-1.5 text-white animate-pulse" />
                LOCUTOR NO AR (DUCKING ATIVO)
              </>
            ) : (
              <>
                <MicOff className="w-4 h-4 mr-1.5 text-zinc-400" />
                ATIVAR LOCUTOR (MIC)
              </>
            )}
          </Button>
        </div>
      </div>

      {/* ── Main Studio Grid (Cockpit) ──────────────────────────────────── */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
        {/* Left 3 Columns: Waveform, Transport, and Cartridge Pad */}
        <div className="lg:col-span-3 flex flex-col gap-4">
          {/* Interactive Waveform with Broadcast Markers */}
          <WaveformMarker
            durationMs={displayTrack.durationMs}
            positionMs={displayTrack.positionMs}
            cueInMs={displayTrack.cueInMs}
            cueOutMs={displayTrack.cueOutMs}
            introMs={displayTrack.introMs}
            outroMs={displayTrack.outroMs}
            title={displayTrack.title}
            artist={displayTrack.artist}
            onSeek={seek}
            onSetMarker={handleSetMarker}
          />

          {/* Transport Controls Bar */}
          <div className="bg-zinc-950/90 border border-zinc-800 rounded-xl p-4 shadow-xl flex flex-wrap items-center justify-between gap-4">
            {/* Playback Buttons */}
            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="icon"
                onClick={() => seek(0)}
                className="h-10 w-10 border-zinc-700 bg-zinc-900 hover:bg-zinc-800 text-zinc-300"
              >
                <SkipBack className="w-4 h-4" />
              </Button>

              {isPlaying ? (
                <Button
                  onClick={pause}
                  className="h-12 px-6 bg-amber-600 hover:bg-amber-500 text-white font-bold text-sm flex items-center gap-2 shadow-lg shadow-amber-600/30"
                >
                  <Pause className="w-5 h-5 fill-current" /> PAUSAR
                </Button>
              ) : (
                <Button
                  onClick={() => play()}
                  className="h-12 px-6 bg-blue-600 hover:bg-blue-500 text-white font-bold text-sm flex items-center gap-2 shadow-lg shadow-blue-600/30"
                >
                  <Play className="w-5 h-5 fill-current" /> EXECUTAR
                </Button>
              )}

              <Button
                variant="outline"
                size="icon"
                onClick={stop}
                className="h-10 w-10 border-zinc-700 bg-zinc-900 hover:bg-red-950/40 hover:text-red-400 text-zinc-300"
              >
                <Square className="w-4 h-4 fill-current" />
              </Button>

              <Button
                variant="outline"
                size="icon"
                onClick={() => play({ title: 'Próxima Faixa (Auto-DJ)', artist: 'RadioHub Queue' })}
                className="h-10 w-10 border-zinc-700 bg-zinc-900 hover:bg-zinc-800 text-zinc-300"
              >
                <SkipForward className="w-4 h-4" />
              </Button>
            </div>

            {/* Master Volume Slider */}
            <div className="flex items-center gap-3 w-64 bg-zinc-900/80 p-2 px-3 rounded-lg border border-zinc-800">
              <button
                onClick={toggleMute}
                className="text-zinc-400 hover:text-white transition-colors"
              >
                {isMuted || masterVolume === 0 ? (
                  <VolumeX className="w-5 h-5 text-red-400" />
                ) : (
                  <Volume2 className="w-5 h-5 text-blue-400" />
                )}
              </button>
              <div className="flex-1">
                <Slider
                  value={[isMuted ? 0 : masterVolume]}
                  min={0}
                  max={100}
                  step={1}
                  onValueChange={handleVolumeChange}
                  className="cursor-pointer"
                />
              </div>
              <span className="text-xs font-mono text-zinc-400 w-8 text-right font-bold">
                {isMuted ? '0%' : `${masterVolume}%`}
              </span>
            </div>
          </div>

          {/* 8-Pad Instant Cartridge Pad */}
          <CartridgePad
            onTrigger={triggerCartridge}
            onStop={stopCartridge}
            activeOverlays={activeOverlays}
          />
        </div>

        {/* Right 1 Column: VU Meter, Format Clock and Queue */}
        <div className="flex flex-col gap-4">
          {/* Stereo VU Meter */}
          <VuMeter
            levels={vuLevels}
            label="SAÍDA BROADCAST MASTER"
            isLocutorActive={isLocutorActive}
          />

          {/* Format Clock Card */}
          <div className="bg-zinc-950/90 border border-zinc-800 rounded-xl p-3.5 shadow-xl flex flex-col gap-2.5">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-mono uppercase text-zinc-400 font-bold flex items-center gap-1.5">
                <Layers className="w-3.5 h-3.5 text-blue-400" /> Relógio de Programação
              </span>
              <Badge variant="outline" className="text-[10px] text-zinc-400 font-mono">
                BLOCO 60 MIN
              </Badge>
            </div>

            <div className="flex flex-col gap-1.5 text-xs font-mono">
              <div className="flex items-center justify-between p-2 rounded bg-zinc-900/90 border border-zinc-800/80">
                <span className="text-zinc-300">Min 00 - 15</span>
                <span className="text-blue-400 font-bold">Música Non-Stop</span>
              </div>
              <div className="flex items-center justify-between p-2 rounded bg-amber-950/30 border border-amber-500/20">
                <span className="text-zinc-300">Min 15 - 18</span>
                <span className="text-amber-400 font-bold">Break Comercial</span>
              </div>
              <div className="flex items-center justify-between p-2 rounded bg-cyan-950/30 border border-cyan-500/20">
                <span className="text-zinc-300">Min 18 - 20</span>
                <span className="text-cyan-400 font-bold">Giro de Notícias</span>
              </div>
              <div className="flex items-center justify-between p-2 rounded bg-zinc-900/90 border border-zinc-800/80">
                <span className="text-zinc-300">Min 20 - 35</span>
                <span className="text-blue-400 font-bold">Top Hits do Dia</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
