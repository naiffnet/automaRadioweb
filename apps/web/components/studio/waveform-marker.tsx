'use client'

import React, { useRef, useMemo } from 'react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Disc, Flag, Clock } from 'lucide-react'

interface WaveformMarkerProps {
  durationMs: number
  positionMs: number
  cueInMs?: number
  cueOutMs?: number
  introMs?: number
  outroMs?: number
  title?: string
  artist?: string
  onSeek?: (positionMs: number) => void
  onSetMarker?: (type: 'cueIn' | 'intro' | 'outro' | 'cueOut', ms: number) => void
}

export function WaveformMarker({
  durationMs = 180000,
  positionMs = 0,
  cueInMs = 0,
  cueOutMs,
  introMs = 0,
  outroMs = 0,
  title = 'Sem faixa no ar',
  artist = 'Estúdio RadioHub',
  onSeek,
  onSetMarker,
}: WaveformMarkerProps) {
  const containerRef = useRef<HTMLDivElement>(null)

  const effectiveCueOut = cueOutMs || durationMs
  const progressRatio = durationMs > 0 ? Math.min(1.0, positionMs / durationMs) : 0

  // Format milliseconds into mm:ss.d
  const formatMs = (ms: number) => {
    const totalSec = Math.floor(ms / 1000)
    const minutes = Math.floor(totalSec / 60)
    const seconds = totalSec % 60
    const tenths = Math.floor((ms % 1000) / 100)
    return `${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}.${tenths}`
  }

  // Pre-generate procedural waveform peaks for visual fidelity
  const peaks = useMemo(() => {
    const bars = 80
    return Array.from({ length: bars }).map((_, i) => {
      // Deterministic smooth waveform envelope
      const norm = i / bars
      const envelope = Math.sin(norm * Math.PI)
      const detail = Math.sin(i * 0.7) * 0.3 + Math.cos(i * 1.5) * 0.2
      return Math.max(0.15, Math.min(1.0, (envelope * 0.6 + 0.3) + detail * 0.2))
    })
  }, [])

  const handleWaveformClick = (e: React.MouseEvent<HTMLDivElement>) => {
    if (!containerRef.current || !onSeek || durationMs <= 0) return
    const rect = containerRef.current.getBoundingClientRect()
    const clickX = e.clientX - rect.left
    const ratio = Math.max(0, Math.min(1.0, clickX / rect.width))
    onSeek(Math.round(ratio * durationMs))
  }

  return (
    <div className="w-full bg-zinc-950/90 border border-zinc-800 rounded-xl p-4 shadow-xl flex flex-col gap-3">
      {/* Track Info Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-blue-600/20 border border-blue-500/40 flex items-center justify-center text-blue-400">
            <Disc className="w-5 h-5 animate-[spin_4s_linear_infinite]" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-zinc-100 tracking-wide line-clamp-1">{title}</h3>
            <p className="text-xs text-zinc-400 line-clamp-1">{artist}</p>
          </div>
        </div>

        <div className="flex items-center gap-4 text-xs font-mono">
          <div className="flex items-center gap-1.5 text-zinc-300 bg-zinc-900 px-2.5 py-1 rounded-md border border-zinc-800">
            <Clock className="w-3.5 h-3.5 text-blue-400" />
            <span>{formatMs(positionMs)}</span>
            <span className="text-zinc-600">/</span>
            <span className="text-zinc-500">{formatMs(durationMs)}</span>
          </div>
          <div className="text-zinc-400 bg-zinc-900 px-2.5 py-1 rounded-md border border-zinc-800">
            Restante: <span className="text-amber-400 font-bold">-{formatMs(Math.max(0, durationMs - positionMs))}</span>
          </div>
        </div>
      </div>

      {/* Interactive Waveform Canvas Container */}
      <div
        ref={containerRef}
        onClick={handleWaveformClick}
        className="relative w-full h-24 bg-zinc-900/90 rounded-lg border border-zinc-800/80 cursor-pointer overflow-hidden group select-none"
      >
        {/* Background Waveform Bars */}
        <div className="absolute inset-0 flex items-center justify-between px-1 gap-[2px]">
          {peaks.map((height, idx) => {
            const barPos = idx / peaks.length
            const isPlayed = barPos <= progressRatio
            const isInsideCue =
              barPos >= cueInMs / durationMs &&
              barPos <= effectiveCueOut / durationMs

            let barColor = isPlayed
              ? 'bg-blue-500 shadow-[0_0_8px_rgba(59,130,246,0.5)]'
              : isInsideCue
              ? 'bg-zinc-600 group-hover:bg-zinc-500'
              : 'bg-zinc-800/60'

            return (
              <div
                key={idx}
                style={{ height: `${Math.round(height * 100)}%` }}
                className={`w-full rounded-full transition-colors duration-100 ${barColor}`}
              />
            )
          })}
        </div>

        {/* Marker: Cue-In (Green) */}
        {cueInMs > 0 && (
          <div
            style={{ left: `${(cueInMs / durationMs) * 100}%` }}
            className="absolute top-0 bottom-0 w-[2px] bg-emerald-400 z-10 pointer-events-none"
          >
            <span className="absolute top-1 left-1 text-[9px] font-mono bg-emerald-950/90 text-emerald-300 px-1 rounded border border-emerald-500/40">
              CUE IN
            </span>
          </div>
        )}

        {/* Marker: Intro / Vocal (Cyan) */}
        {introMs > 0 && (
          <div
            style={{ left: `${(introMs / durationMs) * 100}%` }}
            className="absolute top-0 bottom-0 w-[2px] bg-cyan-400 border-dashed z-10 pointer-events-none"
          >
            <span className="absolute bottom-1 left-1 text-[9px] font-mono bg-cyan-950/90 text-cyan-300 px-1 rounded border border-cyan-500/40">
              VOCAL
            </span>
          </div>
        )}

        {/* Marker: Outro / Segue (Amber) */}
        {outroMs > 0 && (
          <div
            style={{ left: `${((effectiveCueOut - outroMs) / durationMs) * 100}%` }}
            className="absolute top-0 bottom-0 w-[2px] bg-amber-400 z-10 pointer-events-none"
          >
            <span className="absolute bottom-1 right-1 text-[9px] font-mono bg-amber-950/90 text-amber-300 px-1 rounded border border-amber-500/40">
              SEGUE
            </span>
          </div>
        )}

        {/* Marker: Cue-Out (Red) */}
        {effectiveCueOut < durationMs && (
          <div
            style={{ left: `${(effectiveCueOut / durationMs) * 100}%` }}
            className="absolute top-0 bottom-0 w-[2px] bg-red-500 z-10 pointer-events-none"
          >
            <span className="absolute top-1 right-1 text-[9px] font-mono bg-red-950/90 text-red-300 px-1 rounded border border-red-500/40">
              CUE OUT
            </span>
          </div>
        )}

        {/* Current Playhead Cursor */}
        <div
          style={{ left: `${progressRatio * 100}%` }}
          className="absolute top-0 bottom-0 w-[2px] bg-white shadow-[0_0_12px_rgba(255,255,255,1)] z-20 pointer-events-none transition-all duration-75"
        >
          <div className="w-2.5 h-2.5 bg-white rounded-full -ml-[4px] -mt-1 shadow" />
        </div>
      </div>

      {/* Cue Marking Controls Toolbar */}
      {onSetMarker && (
        <div className="flex items-center justify-between pt-1 border-t border-zinc-800/60">
          <span className="text-[11px] font-mono text-zinc-400">
            Marcadores Broadcast:
          </span>
          <div className="flex items-center gap-2">
            <Button
              size="sm"
              variant="outline"
              onClick={() => onSetMarker('cueIn', positionMs)}
              className="h-6 text-[11px] px-2 text-emerald-400 border-emerald-500/30 hover:bg-emerald-950/40"
            >
              <Flag className="w-3 h-3 mr-1" /> Marcar Cue-In
            </Button>
            <Button
              size="sm"
              variant="outline"
              onClick={() => onSetMarker('intro', positionMs)}
              className="h-6 text-[11px] px-2 text-cyan-400 border-cyan-500/30 hover:bg-cyan-950/40"
            >
              <Flag className="w-3 h-3 mr-1" /> Marcar Intro
            </Button>
            <Button
              size="sm"
              variant="outline"
              onClick={() => onSetMarker('outro', durationMs - positionMs)}
              className="h-6 text-[11px] px-2 text-amber-400 border-amber-500/30 hover:bg-amber-950/40"
            >
              <Flag className="w-3 h-3 mr-1" /> Marcar Outro
            </Button>
            <Button
              size="sm"
              variant="outline"
              onClick={() => onSetMarker('cueOut', positionMs)}
              className="h-6 text-[11px] px-2 text-red-400 border-red-500/30 hover:bg-red-950/40"
            >
              <Flag className="w-3 h-3 mr-1" /> Marcar Cue-Out
            </Button>
          </div>
        </div>
      )}
    </div>
  )
}
