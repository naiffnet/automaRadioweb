'use client'

import React, { useEffect, useState } from 'react'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Zap, Square, Volume2, Plus, Sparkles } from 'lucide-react'

export interface CartridgeSlot {
  id: number
  name: string
  fileUrl: string
  color: string
  hotkey: string
  durationSec?: number
}

interface CartridgePadProps {
  onTrigger: (slotId: number, fileUrl: string, name: string) => void
  onStop: (slotId: number) => void
  activeOverlays?: string[]
}

const DEFAULT_SLOTS: CartridgeSlot[] = [
  { id: 1, name: 'Vinheta Principal', fileUrl: '/audio/vinheta_abertura.mp3', color: 'from-blue-600 to-indigo-700', hotkey: '1', durationSec: 5 },
  { id: 2, name: 'Aplausos Auditório', fileUrl: '/audio/aplausos.mp3', color: 'from-emerald-600 to-teal-700', hotkey: '2', durationSec: 8 },
  { id: 3, name: 'Transição Sonora', fileUrl: '/audio/transicao.mp3', color: 'from-amber-600 to-orange-700', hotkey: '3', durationSec: 4 },
  { id: 4, name: 'Hora Certa', fileUrl: '/audio/hora_certa.mp3', color: 'from-violet-600 to-purple-700', hotkey: '4', durationSec: 6 },
  { id: 5, name: 'Comercial Patrocínio', fileUrl: '/audio/patrocinio.mp3', color: 'from-pink-600 to-rose-700', hotkey: '5', durationSec: 15 },
  { id: 6, name: 'Giro de Notícias', fileUrl: '/audio/news_flash.mp3', color: 'from-cyan-600 to-blue-700', hotkey: '6', durationSec: 10 },
  { id: 7, name: 'Risada Efeito', fileUrl: '/audio/risada.mp3', color: 'from-yellow-600 to-amber-700', hotkey: '7', durationSec: 3 },
  { id: 8, name: 'Encerramento', fileUrl: '/audio/encerramento.mp3', color: 'from-red-600 to-rose-800', hotkey: '8', durationSec: 7 },
]

export function CartridgePad({ onTrigger, onStop, activeOverlays = [] }: CartridgePadProps) {
  const [slots, setSlots] = useState<CartridgeSlot[]>(DEFAULT_SLOTS)
  const [activeSlotIds, setActiveSlotIds] = useState<Set<number>>(new Set())

  // Listen to global keyboard shortcuts (Keys 1-8)
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      // Ignore if typing inside input or textarea
      if (['INPUT', 'TEXTAREA'].includes((e.target as HTMLElement)?.tagName)) {
        return
      }

      const keyNum = parseInt(e.key, 10)
      if (keyNum >= 1 && keyNum <= 8) {
        e.preventDefault()
        const slot = slots.find((s) => s.id === keyNum)
        if (slot) {
          handlePadClick(slot)
        }
      }
    }

    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [slots, activeSlotIds])

  const handlePadClick = (slot: CartridgeSlot) => {
    const isActive = activeSlotIds.has(slot.id)

    if (isActive) {
      // Stop slot
      activeSlotIds.delete(slot.id)
      setActiveSlotIds(new Set(activeSlotIds))
      onStop(slot.id)
    } else {
      // Fire slot
      const nextActive = new Set(activeSlotIds)
      nextActive.add(slot.id)
      setActiveSlotIds(nextActive)
      onTrigger(slot.id, slot.fileUrl, slot.name)

      // Auto-turn off indicator after estimated duration
      if (slot.durationSec) {
        setTimeout(() => {
          setActiveSlotIds((prev) => {
            const updated = new Set(prev)
            updated.delete(slot.id)
            return updated
          })
        }, slot.durationSec * 1000)
      }
    }
  }

  const stopAllPads = () => {
    for (const id of activeSlotIds) {
      onStop(id)
    }
    setActiveSlotIds(new Set())
  }

  return (
    <div className="bg-zinc-950/90 border border-zinc-800 rounded-xl p-4 shadow-xl flex flex-col gap-3">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Zap className="w-4 h-4 text-amber-400" />
          <h3 className="text-xs font-mono font-bold tracking-wider text-zinc-200 uppercase">
            Cartucheira Instantânea (Atalhos 1 - 8)
          </h3>
        </div>

        {activeSlotIds.size > 0 && (
          <Button
            size="sm"
            variant="destructive"
            onClick={stopAllPads}
            className="h-6 text-[11px] px-2 font-bold"
          >
            <Square className="w-3 h-3 mr-1 fill-current" /> Parar Todas
          </Button>
        )}
      </div>

      {/* 8-Grid Cartridge Buttons */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
        {slots.map((slot) => {
          const isActive = activeSlotIds.has(slot.id)

          return (
            <button
              key={slot.id}
              onClick={() => handlePadClick(slot)}
              className={`relative h-20 rounded-lg p-2.5 text-left border transition-all duration-150 flex flex-col justify-between overflow-hidden group select-none ${
                isActive
                  ? 'border-amber-400 shadow-[0_0_15px_rgba(251,191,36,0.3)] bg-gradient-to-br from-amber-900/60 to-zinc-900 scale-[0.98]'
                  : 'border-zinc-800 bg-zinc-900/80 hover:border-zinc-700 hover:bg-zinc-800/80 active:scale-[0.97]'
              }`}
            >
              {/* Top Row: Hotkey Badge and Status Indicator */}
              <div className="flex items-center justify-between w-full">
                <span className="font-mono text-[11px] font-black bg-zinc-800/80 border border-zinc-700 text-zinc-300 w-5 h-5 rounded flex items-center justify-center shadow-inner">
                  {slot.hotkey}
                </span>

                {isActive ? (
                  <span className="flex items-center gap-1 text-[10px] font-bold text-amber-300 bg-amber-950/80 px-1.5 py-0.5 rounded border border-amber-500/40 animate-pulse">
                    <Volume2 className="w-3 h-3" /> NO AR
                  </span>
                ) : (
                  <span className="text-[10px] font-mono text-zinc-500">
                    {slot.durationSec}s
                  </span>
                )}
              </div>

              {/* Bottom: Cartridge Name */}
              <div className="z-10">
                <p className="text-xs font-semibold text-zinc-100 line-clamp-1 group-hover:text-white">
                  {slot.name}
                </p>
                <p className="text-[10px] text-zinc-400 font-mono">Ducking 30%</p>
              </div>

              {/* Visual Glow Accent Bar */}
              <div
                className={`absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r ${slot.color} ${
                  isActive ? 'h-1.5 animate-pulse' : 'opacity-40'
                }`}
              />
            </button>
          )
        })}
      </div>
    </div>
  )
}
