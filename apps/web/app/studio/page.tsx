'use client'

import React from 'react'
import { BroadcastCockpit } from '@/components/studio/broadcast-cockpit'
import { FileExplorer } from '@/components/studio/file-explorer'
import { Radio, Headphones, Sparkles } from 'lucide-react'

export default function StudioPage() {
  return (
    <div className="container mx-auto py-6 px-4 flex flex-col gap-6">
      {/* Page Title */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-zinc-100 flex items-center gap-2.5">
            <Radio className="w-6 h-6 text-blue-500" />
            Estúdio Web de Transmissão Ao Vivo
          </h1>
          <p className="text-sm text-zinc-400">
            Controle de playout broadcast em tempo real com marcadores, cartucheira e ducking automático.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <span className="text-xs font-mono text-zinc-400 bg-zinc-900 border border-zinc-800 px-3 py-1.5 rounded-lg flex items-center gap-2">
            <Headphones className="w-4 h-4 text-emerald-400" /> Monitoramento Direto Ativo
          </span>
        </div>
      </div>

      {/* Main Playout Cockpit */}
      <BroadcastCockpit />

      {/* Media & Audio Asset Explorer */}
      <div className="mt-2">
        <h2 className="text-lg font-bold text-zinc-200 mb-3 flex items-center gap-2">
          <Sparkles className="w-4 h-4 text-amber-400" /> Explorador de Mídias e Vinhetas
        </h2>
        <FileExplorer />
      </div>
    </div>
  )
}