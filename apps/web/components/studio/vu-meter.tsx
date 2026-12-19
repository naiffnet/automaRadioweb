'use client'

import React from 'react'
import { VuMeterState } from '@/hooks/use-realtime-studio'

interface VuMeterProps {
  levels: VuMeterState
  label?: string
  isLocutorActive?: boolean
}

export function VuMeter({ levels, label = 'MASTER BROADCAST', isLocutorActive = false }: VuMeterProps) {
  // Number of LED segments
  const totalSegments = 24

  const renderChannel = (peakValue: number, rmsValue: number, channelName: string) => {
    // peakValue is 0.0 to 1.0
    const activePeakCount = Math.round(peakValue * totalSegments)
    const activeRmsCount = Math.round(rmsValue * totalSegments)

    return (
      <div className="flex flex-col items-center gap-1">
        <div className="flex flex-col-reverse gap-[2px] h-36 w-4 bg-black/60 rounded p-[2px] border border-zinc-800">
          {Array.from({ length: totalSegments }).map((_, index) => {
            const isPeak = index < activePeakCount
            const isRms = index < activeRmsCount

            // Color coding based on broadcast standard levels
            let colorClass = 'bg-emerald-500' // Safe green zone (< -12 dB)
            if (index >= 16 && index < 21) {
              colorClass = 'bg-amber-400'    // Headroom yellow zone (-12 to -3 dB)
            } else if (index >= 21) {
              colorClass = 'bg-red-500 animate-pulse' // Peak warning zone (-3 dB to 0 dB)
            }

            return (
              <div
                key={index}
                className={`h-full w-full rounded-[1px] transition-all duration-75 ${
                  isPeak
                    ? `${colorClass} shadow-[0_0_4px_rgba(255,255,255,0.4)]`
                    : isRms
                    ? 'bg-zinc-700 opacity-60'
                    : 'bg-zinc-900/60'
                }`}
              />
            )
          })}
        </div>
        <span className="text-[10px] font-mono text-zinc-400 font-bold">{channelName}</span>
      </div>
    )
  }

  return (
    <div className="flex flex-col items-center p-3 bg-zinc-950/80 rounded-xl border border-zinc-800/80 shadow-inner">
      <div className="flex items-center justify-between w-full mb-2 px-1">
        <span className="text-[11px] font-mono uppercase tracking-wider text-zinc-400 font-semibold">
          {label}
        </span>
        {isLocutorActive && (
          <span className="text-[10px] bg-amber-500/20 text-amber-300 font-bold px-1.5 py-0.5 rounded border border-amber-500/40 animate-pulse">
            DUCKING
          </span>
        )}
      </div>

      <div className="flex items-center gap-3">
        {renderChannel(levels.leftPeak, levels.leftRms, 'L')}
        {renderChannel(levels.rightPeak, levels.rightRms, 'R')}
      </div>

      <div className="mt-2 text-[10px] font-mono text-zinc-500 flex justify-between w-full px-2">
        <span>-60dB</span>
        <span>-12dB</span>
        <span className="text-red-400">0dB</span>
      </div>
    </div>
  )
}
