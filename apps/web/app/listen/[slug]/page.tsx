'use client'

import React, { useState, useEffect, useRef } from 'react'
import { useParams } from 'next/navigation'
import {
  Play,
  Pause,
  Volume2,
  VolumeX,
  Radio as RadioIcon,
  Music2,
  Share2,
  MessageSquare,
  Clock,
  Send,
  CheckCircle2,
  AlertCircle,
  Headphones,
} from 'lucide-react'

interface PublicStation {
  id: string
  name: string
  slug: string
  description?: string
  logo?: string
  genre?: string
  city?: string
  country?: string
  streamUrl: string
  bitrate?: number
  format?: string
  primaryColor?: string
  nowPlaying?: {
    title: string
    artist: string
    startedAt?: string
  }
  recentTracks?: Array<{
    id: string
    title: string
    artist: string
    startedAt: string
    durationSec: number
  }>
}

export default function PublicWebListenerPage() {
  const params = useParams()
  const slug = (params?.slug as string) || 'demo'

  const [station, setStation] = useState<PublicStation | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [isPlaying, setIsPlaying] = useState(false)
  const [isBuffering, setIsBuffering] = useState(false)
  const [volume, setVolume] = useState(0.85)
  const [isMuted, setIsMuted] = useState(false)
  const [vuLevels, setVuLevels] = useState<{ left: number; right: number }>({ left: 0.1, right: 0.1 })
  const [nowPlaying, setNowPlaying] = useState<{ title: string; artist: string }>({
    title: 'Conectando à emissora...',
    artist: 'RadioHub Live Stream',
  })
  const [recentTracks, setRecentTracks] = useState<Array<any>>([])
  const [isMessageOpen, setIsMessageOpen] = useState(false)
  const [messageForm, setMessageForm] = useState({ name: '', text: '', trackRequest: '' })
  const [isSending, setIsSending] = useState(false)
  const [sendSuccess, setSendSuccess] = useState(false)
  const [copiedLink, setCopiedLink] = useState(false)

  const audioRef = useRef<HTMLAudioElement | null>(null)
  const wsRef = useRef<WebSocket | null>(null)

  // NEXT_PUBLIC_API_URL already ends in /api/v1 (same convention as lib/api.ts).
  const API_BASE = (process.env.NEXT_PUBLIC_API_URL || 'http://localhost:3001/api/v1').replace(/\/+$/, '')

  // ── Fetch Station Metadata ────────────────────────────────────────────────
  useEffect(() => {
    let isMounted = true

    async function loadStation() {
      setIsLoading(true)
      try {
        const res = await fetch(`${API_BASE}/radios/public/${slug}`)
        if (res.ok) {
          const data: PublicStation = await res.json()
          if (isMounted) {
            setStation(data)
            if (data.nowPlaying?.title) {
              setNowPlaying({
                title: data.nowPlaying.title,
                artist: data.nowPlaying.artist || 'RadioHub',
              })
            }
            if (data.recentTracks) {
              setRecentTracks(data.recentTracks)
            }
          }
        } else {
          // Fallback demo station if not found
          if (isMounted) {
            setStation({
              id: 'demo-station',
              name: 'RadioHub FM',
              slug: 'demo',
              genre: 'Pop / Adult Contemporary',
              city: 'São Paulo',
              streamUrl: 'https://stream.zeno.fm/f3wvbbqmdg8uv',
              primaryColor: '#6366f1',
            })
          }
        }
      } catch (err) {
        console.warn('[WebListener] Could not fetch public station, using fallback:', err)
        if (isMounted) {
          setStation({
            id: 'fallback-station',
            name: 'RadioHub FM',
            slug: 'demo',
            genre: 'Ao Vivo 24h',
            city: 'Brasil',
            streamUrl: 'https://stream.zeno.fm/f3wvbbqmdg8uv',
            primaryColor: '#6366f1',
          })
        }
      } finally {
        if (isMounted) setIsLoading(false)
      }
    }

    loadStation()
    return () => {
      isMounted = false
    }
  }, [slug, API_BASE])

  // ── WebSocket Realtime Telemetry & Now Playing ─────────────────────────────
  useEffect(() => {
    if (!station?.id) return

    const wsUrl = `${API_BASE.replace(/^http/, 'ws')}/realtime/ws?radioId=${station.id}&role=LISTENER`
    let ws: WebSocket | null = null

    try {
      ws = new WebSocket(wsUrl)
      wsRef.current = ws

      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data)
          if (msg.type === 'evt.playback.track_started' && msg.track) {
            setNowPlaying({
              title: msg.track.title || 'Música no ar',
              artist: msg.track.artist || station.name,
            })
            // Add to recent tracks
            setRecentTracks((prev) => [
              {
                id: `rt_${Date.now()}`,
                title: msg.track.title,
                artist: msg.track.artist,
                startedAt: new Date().toISOString(),
                durationSec: 180,
              },
              ...prev.slice(0, 9),
            ])
          } else if (msg.type === 'evt.audio.levels') {
            // Contract: packages/contracts LevelsUpdatedEvent → levels.leftPeak/rightPeak in 0..1
            const clamp = (v: unknown) => Math.min(1, Math.max(0, Number(v) || 0))
            setVuLevels({ left: clamp(msg.levels?.leftPeak), right: clamp(msg.levels?.rightPeak) })
          }
        } catch {}
      }
    } catch {}

    return () => {
      if (ws) {
        ws.close()
        wsRef.current = null
      }
    }
  }, [station?.id, station?.name, API_BASE])

  // ── Audio Element Management ──────────────────────────────────────────────
  const togglePlay = () => {
    if (!audioRef.current || !station?.streamUrl) return

    if (isPlaying) {
      audioRef.current.pause()
      setIsPlaying(false)
    } else {
      setIsBuffering(true)
      audioRef.current.src = station.streamUrl
      audioRef.current
        .play()
        .then(() => {
          setIsPlaying(true)
          setIsBuffering(false)
        })
        .catch((err) => {
          console.error('[WebListener] Playback error:', err)
          setIsBuffering(false)
          setIsPlaying(false)
        })
    }
  }

  const handleVolumeChange = (newVol: number) => {
    setVolume(newVol)
    if (audioRef.current) {
      audioRef.current.volume = newVol
      if (newVol > 0 && isMuted) setIsMuted(false)
    }
  }

  const toggleMute = () => {
    if (!audioRef.current) return
    if (isMuted) {
      audioRef.current.volume = volume || 0.8
      setIsMuted(false)
    } else {
      audioRef.current.volume = 0
      setIsMuted(true)
    }
  }

  // ── Send Message / Music Request ──────────────────────────────────────────
  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!messageForm.name || (!messageForm.text && !messageForm.trackRequest)) return

    setIsSending(true)
    try {
      const res = await fetch(`${API_BASE}/messages/incoming`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          radioId: station?.id,
          senderName: messageForm.name,
          source: 'WEB_LISTENER',
          content: messageForm.trackRequest
            ? `[PEDIDO] ${messageForm.trackRequest} - ${messageForm.text}`
            : messageForm.text,
        }),
      })

      if (res.ok) {
        setSendSuccess(true)
        setMessageForm({ name: '', text: '', trackRequest: '' })
        setTimeout(() => {
          setSendSuccess(false)
          setIsMessageOpen(false)
        }, 2200)
      }
    } catch (err) {
      console.error('[WebListener] Error submitting message:', err)
    } finally {
      setIsSending(false)
    }
  }

  const handleShare = async () => {
    const url = window.location.href
    if (navigator.share) {
      try {
        await navigator.share({
          title: station?.name || 'RadioHub Live',
          text: `Ouça agora ${station?.name} ao vivo na melhor qualidade de áudio!`,
          url,
        })
      } catch {}
    } else {
      navigator.clipboard.writeText(url)
      setCopiedLink(true)
      setTimeout(() => setCopiedLink(false), 2000)
    }
  }

  const primaryColor = station?.primaryColor || '#6366f1'

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col justify-between selection:bg-indigo-500 selection:text-white">
      {/* Hidden Audio Element */}
      <audio
        ref={audioRef}
        preload="none"
        onWaiting={() => setIsBuffering(true)}
        onPlaying={() => setIsBuffering(false)}
        onError={() => {
          setIsBuffering(false)
          setIsPlaying(false)
        }}
      />

      {/* Top Header */}
      <header className="border-b border-slate-800/80 bg-slate-900/60 backdrop-blur-md px-6 py-4 flex items-center justify-between sticky top-0 z-20">
        <div className="flex items-center gap-3">
          <div
            className="w-10 h-10 rounded-xl flex items-center justify-center shadow-lg font-bold text-white tracking-wider"
            style={{ backgroundColor: primaryColor }}
          >
            <RadioIcon className="w-5 h-5 text-white" />
          </div>
          <div>
            <h1 className="text-base font-bold tracking-tight text-white flex items-center gap-2">
              {station?.name || 'RadioHub'}
              <span className="flex items-center gap-1.5 px-2 py-0.5 rounded-full text-[10px] font-semibold tracking-wider uppercase bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-ping" />
                AO VIVO
              </span>
            </h1>
            <p className="text-xs text-slate-400">
              {station?.genre || 'Transmissão Oficial'} {station?.city ? `• ${station.city}` : ''}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={handleShare}
            className="p-2 rounded-lg bg-slate-800/80 hover:bg-slate-700 text-slate-300 hover:text-white transition-colors flex items-center gap-1.5 text-xs font-medium"
            title="Compartilhar emissora"
          >
            <Share2 className="w-4 h-4" />
            <span className="hidden sm:inline">{copiedLink ? 'Copiado!' : 'Compartilhar'}</span>
          </button>

          <button
            onClick={() => setIsMessageOpen(true)}
            className="px-3 py-2 rounded-lg bg-indigo-600/90 hover:bg-indigo-500 text-white transition-colors flex items-center gap-1.5 text-xs font-semibold shadow-lg shadow-indigo-600/20"
          >
            <MessageSquare className="w-4 h-4" />
            <span className="hidden sm:inline">Pedir Música / Recado</span>
          </button>
        </div>
      </header>

      {/* Main Broadcast Hero */}
      <main className="flex-1 flex flex-col items-center justify-center px-4 py-8 max-w-4xl mx-auto w-full">
        {/* Glow Ambient Backdrop */}
        <div
          className="absolute w-72 h-72 sm:w-96 sm:h-96 rounded-full blur-3xl opacity-20 pointer-events-none -z-10"
          style={{ backgroundColor: primaryColor }}
        />

        {/* Center Vinyl / Station Art Cover */}
        <div className="relative group mb-8">
          <div
            className={`w-52 h-52 sm:w-64 sm:h-64 rounded-full border-4 border-slate-800 shadow-2xl flex items-center justify-center relative overflow-hidden transition-all duration-700 ${
              isPlaying ? 'animate-[spin_18s_linear_infinite]' : ''
            }`}
            style={{
              boxShadow: isPlaying ? `0 0 50px -10px ${primaryColor}` : 'none',
              background: 'radial-gradient(circle, #1e293b 0%, #0f172a 100%)',
            }}
          >
            {/* Vinyl grooves pattern */}
            <div className="absolute inset-2 rounded-full border border-slate-700/40" />
            <div className="absolute inset-6 rounded-full border border-slate-700/30" />
            <div className="absolute inset-10 rounded-full border border-slate-700/20" />
            <div className="absolute inset-16 rounded-full border border-slate-700/20" />

            {/* Center Label */}
            <div
              className="w-20 h-20 sm:w-24 sm:h-24 rounded-full flex flex-col items-center justify-center p-2 text-center shadow-inner z-10"
              style={{ backgroundColor: primaryColor }}
            >
              <RadioIcon className="w-6 h-6 text-white mb-1" />
              <span className="text-[10px] font-bold text-white uppercase tracking-tighter truncate max-w-full">
                {station?.name || 'RadioHub'}
              </span>
            </div>
          </div>

          {/* Quick Play/Pause Center Overlay */}
          <button
            onClick={togglePlay}
            disabled={isLoading}
            className="absolute inset-0 m-auto w-16 h-16 rounded-full bg-slate-900/80 hover:bg-slate-900 border border-slate-700 text-white flex items-center justify-center shadow-2xl backdrop-blur-sm transition-transform active:scale-95 z-20 group-hover:scale-105"
            aria-label={isPlaying ? 'Pausar' : 'Reproduzir'}
          >
            {isBuffering ? (
              <span className="w-6 h-6 border-2 border-indigo-400 border-t-transparent rounded-full animate-spin" />
            ) : isPlaying ? (
              <Pause className="w-7 h-7 text-white fill-white" />
            ) : (
              <Play className="w-7 h-7 text-white fill-white ml-1" />
            )}
          </button>
        </div>

        {/* Dynamic Animated Soundwave Bars */}
        <div className="flex items-end gap-1.5 h-10 mb-6">
          {Array.from({ length: 24 }).map((_, i) => {
            const factor = Math.sin((i / 24) * Math.PI)
            const activeLevel = isPlaying ? Math.max(0.15, (vuLevels.left + vuLevels.right) / 2) : 0.08
            const barHeight = Math.max(4, Math.round(activeLevel * 36 * factor + Math.random() * (isPlaying ? 8 : 2)))
            return (
              <div
                key={i}
                className="w-1.5 rounded-full transition-all duration-150"
                style={{
                  height: `${barHeight}px`,
                  backgroundColor: isPlaying ? primaryColor : '#334155',
                  opacity: isPlaying ? 0.9 : 0.3,
                }}
              />
            )
          })}
        </div>

        {/* Now Playing Information */}
        <div className="text-center max-w-md w-full mb-6">
          <p className="text-xs uppercase tracking-widest font-semibold text-slate-400 mb-1 flex items-center justify-center gap-1.5">
            <Music2 className="w-3.5 h-3.5 text-indigo-400" />
            No Ar Agora
          </p>
          <h2 className="text-xl sm:text-2xl font-extrabold text-white tracking-tight truncate px-2">
            {nowPlaying.title}
          </h2>
          <p className="text-sm sm:text-base text-slate-300 font-medium truncate mt-0.5">
            {nowPlaying.artist}
          </p>
        </div>

        {/* Controls Bar */}
        <div className="flex items-center gap-4 bg-slate-900/70 border border-slate-800 rounded-2xl px-6 py-3.5 backdrop-blur-md shadow-xl w-full max-w-md justify-between">
          <button
            onClick={togglePlay}
            disabled={isLoading}
            className="w-11 h-11 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white flex items-center justify-center transition-colors shadow-lg shadow-indigo-600/30 flex-shrink-0"
          >
            {isBuffering ? (
              <span className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin" />
            ) : isPlaying ? (
              <Pause className="w-5 h-5 fill-white" />
            ) : (
              <Play className="w-5 h-5 fill-white ml-0.5" />
            )}
          </button>

          {/* Volume Slider */}
          <div className="flex items-center gap-3 flex-1 ml-3">
            <button
              onClick={toggleMute}
              className="text-slate-400 hover:text-white transition-colors"
              title={isMuted ? 'Desmutar' : 'Mutar'}
            >
              {isMuted || volume === 0 ? (
                <VolumeX className="w-5 h-5 text-rose-400" />
              ) : (
                <Volume2 className="w-5 h-5" />
              )}
            </button>
            <input
              type="range"
              min="0"
              max="1"
              step="0.01"
              value={isMuted ? 0 : volume}
              onChange={(e) => handleVolumeChange(parseFloat(e.target.value))}
              className="w-full h-1.5 bg-slate-700 rounded-lg appearance-none cursor-pointer accent-indigo-500"
            />
          </div>

          <div className="flex items-center gap-1.5 text-xs text-slate-400 pl-2 border-l border-slate-800">
            <Headphones className="w-4 h-4 text-emerald-400" />
            <span className="font-semibold text-slate-300">HD</span>
          </div>
        </div>

        {/* Recently Played Playlist */}
        {recentTracks.length > 0 && (
          <div className="mt-8 w-full max-w-md bg-slate-900/40 border border-slate-800/80 rounded-2xl p-4 backdrop-blur-sm">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-3 flex items-center gap-1.5">
              <Clock className="w-3.5 h-3.5 text-slate-400" />
              Tocadas Recentemente
            </h3>
            <div className="space-y-2 max-h-48 overflow-y-auto pr-1">
              {recentTracks.slice(0, 5).map((track, idx) => (
                <div
                  key={track.id || idx}
                  className="flex items-center justify-between text-xs py-1.5 border-b border-slate-800/50 last:border-0"
                >
                  <div className="truncate pr-2">
                    <p className="font-semibold text-slate-200 truncate">{track.title}</p>
                    <p className="text-slate-400 truncate">{track.artist}</p>
                  </div>
                  <span className="text-[10px] text-slate-500 font-mono flex-shrink-0">
                    {new Date(track.startedAt).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-900 bg-slate-950/80 px-6 py-4 text-center text-xs text-slate-500">
        <p>
          Transmitido com tecnologia{' '}
          <span className="font-semibold text-slate-400">RadioHub Ecossistema</span> • Áudio estéreo 320 kbps EBU R128
        </p>
      </footer>

      {/* Interactive Message / Request Modal */}
      {isMessageOpen && (
        <div className="fixed inset-0 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4 z-50 animate-in fade-in duration-200">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl max-w-md w-full p-6 shadow-2xl relative">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                <MessageSquare className="w-5 h-5 text-indigo-400" />
                Mural do Ouvinte
              </h3>
              <button
                onClick={() => setIsMessageOpen(false)}
                className="text-slate-400 hover:text-white text-sm font-bold p-1"
              >
                ✕
              </button>
            </div>

            {sendSuccess ? (
              <div className="py-8 text-center space-y-2">
                <CheckCircle2 className="w-12 h-12 text-emerald-400 mx-auto" />
                <h4 className="text-base font-bold text-white">Mensagem Enviada!</h4>
                <p className="text-xs text-slate-400">
                  Seu recado chegou ao estúdio e logo será lido pelo locutor.
                </p>
              </div>
            ) : (
              <form onSubmit={handleSendMessage} className="space-y-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Seu Nome / Cidade</label>
                  <input
                    type="text"
                    required
                    placeholder="Ex: Carlos - São Paulo"
                    value={messageForm.name}
                    onChange={(e) => setMessageForm({ ...messageForm, name: e.target.value })}
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-sm text-white focus:outline-none focus:border-indigo-500"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">
                    Qual música você quer ouvir? (Opcional)
                  </label>
                  <input
                    type="text"
                    placeholder="Ex: Legião Urbana - Tempo Perdido"
                    value={messageForm.trackRequest}
                    onChange={(e) => setMessageForm({ ...messageForm, trackRequest: e.target.value })}
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-sm text-white focus:outline-none focus:border-indigo-500"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Seu Recado para o Estúdio</label>
                  <textarea
                    rows={3}
                    required
                    placeholder="Mande um abraço para a família ou dê sua opinião sobre a rádio..."
                    value={messageForm.text}
                    onChange={(e) => setMessageForm({ ...messageForm, text: e.target.value })}
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-sm text-white focus:outline-none focus:border-indigo-500 resize-none"
                  />
                </div>

                <div className="flex justify-end gap-2 pt-2">
                  <button
                    type="button"
                    onClick={() => setIsMessageOpen(false)}
                    className="px-4 py-2 rounded-xl text-xs font-medium text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
                  >
                    Cancelar
                  </button>
                  <button
                    type="submit"
                    disabled={isSending}
                    className="px-5 py-2 rounded-xl text-xs font-semibold bg-indigo-600 hover:bg-indigo-500 text-white transition-colors flex items-center gap-1.5 shadow-lg shadow-indigo-600/30"
                  >
                    {isSending ? (
                      <span className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                    ) : (
                      <Send className="w-3.5 h-3.5" />
                    )}
                    Enviar ao Estúdio
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
