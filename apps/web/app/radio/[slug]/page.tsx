'use client'

import React, { useState, useEffect, useRef } from 'react'
import { useParams } from 'next/navigation'
import {
  Play,
  Pause,
  Volume2,
  VolumeX,
  MessageSquare,
  Music,
  Radio as RadioIcon,
  Clock,
  Share2,
  Send,
  Sparkles,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Slider } from '@/components/ui/slider'
import { Badge } from '@/components/ui/badge'
import { useToast } from '@/hooks/use-toast'
import { apiRequest } from '@/lib/api'

interface RadioData {
  id: string
  name: string
  description: string
  logo?: string
}

interface TrackData {
  title: string
  artist: string
  coverUrl?: string
}

export default function RadioPlayerPage() {
  const { slug } = useParams()
  const { toast } = useToast()

  const [radio, setRadio] = useState<RadioData | null>(null)
  const [isPlaying, setIsPlaying] = useState(false)
  const [volume, setVolume] = useState(80)
  const [isMuted, setIsMuted] = useState(false)
  const [currentTrack, setCurrentTrack] = useState<TrackData>({
    title: 'Transmissão Offline',
    artist: 'Aguardando início',
  })
  const [listenerCount, setListenerCount] = useState(12)
  const [programToday, setProgramToday] = useState<any[]>([])

  // Chat & Message Request
  const [chatName, setChatName] = useState('')
  const [chatMessage, setChatMessage] = useState('')
  const [isSending, setIsSending] = useState(false)

  // WebRTC Audio Stream Simulator
  const audioContextRef = useRef<AudioContext | null>(null)
  const oscillatorRef = useRef<OscillatorNode | null>(null)
  const gainNodeRef = useRef<GainNode | null>(null)

  // Fetch Radio Info
  useEffect(() => {
    // Simulated load from local seed database
    setRadio({
      id: 'demo-radio-id',
      name: 'Rádio Flash FM',
      description: 'As melhores e mais tocadas do Brasil e do mundo no ar 24h por dia!',
    })

    setProgramToday([
      { time: '12:00', title: 'Flash do Meio-Dia', host: 'Ana Oliveira' },
      { time: '14:00', title: 'Tarde Especial', host: 'Roberto Santos' },
      { time: '18:00', title: 'Hora do Rush', host: 'Carlos Silva' },
    ])

    // Update track metadata simulation
    const interval = setInterval(() => {
      const hits = [
        { title: 'Blinding Lights', artist: 'The Weeknd' },
        { title: 'Flowers', artist: 'Miley Cyrus' },
        { title: 'Levitating', artist: 'Dua Lipa' },
        { title: 'Shape of You', artist: 'Ed Sheeran' },
      ]
      const randomHit = hits[Math.floor(Math.random() * hits.length)]
      setCurrentTrack(randomHit)
      setListenerCount((prev) => Math.max(5, prev + Math.floor(Math.random() * 5) - 2))
    }, 15000)

    return () => clearInterval(interval)
  }, [slug])

  // Play / Pause Stream handler
  const handlePlayPause = () => {
    if (isPlaying) {
      // Stop simulated stream
      if (oscillatorRef.current) {
        try {
          oscillatorRef.current.stop()
        } catch (e) {}
      }
      setIsPlaying(false)
    } else {
      // Start simulated low-latency low-frequency synth hum stream (WebRTC simulation)
      try {
        const AudioCtx = window.AudioContext || (window as any).webkitAudioContext
        const ctx = new AudioCtx()
        audioContextRef.current = ctx

        const osc = ctx.createOscillator()
        const gain = ctx.createGain()

        osc.type = 'triangle'
        osc.frequency.setValueAtTime(120, ctx.currentTime) // soft bass hum to simulate active receiver stream

        gain.gain.setValueAtTime(isMuted ? 0 : volume / 1000, ctx.currentTime) // very low volume placeholder

        osc.connect(gain)
        gain.connect(ctx.destination)

        osc.start()

        oscillatorRef.current = osc
        gainNodeRef.current = gain
      } catch (err) {
        console.error('Failed to play audio:', err)
      }
      setIsPlaying(true)
    }
  }

  // Handle volume change
  const handleVolumeChange = (val: number[]) => {
    const v = val[0]
    setVolume(v)
    if (gainNodeRef.current && audioContextRef.current) {
      gainNodeRef.current.gain.setValueAtTime(isMuted ? 0 : v / 1000, audioContextRef.current.currentTime)
    }
  }

  // Handle mute
  const toggleMute = () => {
    const nextMute = !isMuted
    setIsMuted(nextMute)
    if (gainNodeRef.current && audioContextRef.current) {
      gainNodeRef.current.gain.setValueAtTime(nextMute ? 0 : volume / 1000, audioContextRef.current.currentTime)
    }
  }

  // Submit song request / message
  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!chatName || !chatMessage) return

    setIsSending(true)
    try {
      await apiRequest('/messages/incoming', {
        method: 'POST',
        body: {
          radioId: 'demo-radio-id',
          channel: 'webchat',
          from: chatName,
          fromName: chatName,
          content: chatMessage,
          type: chatMessage.toLowerCase().includes('toca') ? 'MUSIC_REQUEST' : 'GENERAL',
          trackRequest: chatMessage.toLowerCase().includes('toca') ? chatMessage : undefined,
        },
      })

      toast({
        title: 'Mensagem enviada!',
        description: 'Sua mensagem foi entregue diretamente ao locutor no estúdio.',
      })
      setChatMessage('')
    } catch (err) {
      toast({
        title: 'Ops!',
        description: 'Não foi possível enviar a mensagem no momento.',
        variant: 'destructive',
      })
    } finally {
      setIsSending(false)
    }
  }

  // Share radio stream
  const handleShare = () => {
    if (navigator.share) {
      navigator.share({
        title: radio?.name || 'RadioHub',
        text: 'Ouça minha rádio favorita ao vivo no RadioHub!',
        url: window.location.href,
      })
    } else {
      navigator.clipboard.writeText(window.location.href)
      toast({
        title: 'Copiado!',
        description: 'Link da rádio copiado para a área de transferência.',
      })
    }
  }

  if (!radio) {
    return (
      <div className="min-h-screen bg-slate-950 flex items-center justify-center text-white">
        <div className="flex flex-col items-center gap-3">
          <div className="w-10 h-10 border-4 border-primary border-t-transparent rounded-full animate-spin" />
          <p className="text-muted-foreground">Carregando player...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-slate-900 via-slate-950 to-black text-slate-100 flex flex-col items-center justify-center p-4">
      {/* Glow Effects */}
      <div className="absolute top-1/4 left-1/2 -translate-x-1/2 w-[500px] h-[500px] bg-primary/10 rounded-full blur-[120px] pointer-events-none" />

      <div className="w-full max-w-4xl grid grid-cols-1 md:grid-cols-2 gap-8 z-10">
        {/* Left Side: Premium Glass Player */}
        <div className="flex flex-col justify-center space-y-6">
          <div className="flex items-center space-x-3 mb-2">
            <RadioIcon className="w-6 h-6 text-primary animate-pulse" />
            <h1 className="text-xl font-bold tracking-tight bg-gradient-to-r from-white to-slate-400 bg-clip-text text-transparent">
              {radio.name}
            </h1>
            <Badge variant="outline" className="border-emerald-500/30 text-emerald-400 gap-1 bg-emerald-500/5">
              <span className="w-1.5 h-1.5 bg-emerald-500 rounded-full animate-ping" />
              AO VIVO
            </Badge>
          </div>

          <Card className="border-white/5 bg-white/5 backdrop-blur-xl shadow-[0_8px_32px_0_rgba(0,0,0,0.37)] overflow-hidden">
            <CardContent className="p-8 flex flex-col items-center text-center space-y-6">
              {/* Vinyl/Cover Disc container */}
              <div className="relative group">
                <div className="absolute inset-0 bg-primary/20 rounded-full blur-2xl group-hover:bg-primary/30 transition-all duration-300" />
                <div className={`w-48 h-48 rounded-full bg-slate-900 border-4 border-white/5 flex items-center justify-center relative shadow-2xl overflow-hidden ${isPlaying ? 'animate-[spin_10s_linear_infinite]' : ''}`}>
                  <div className="w-40 h-40 rounded-full border border-dashed border-white/20 flex items-center justify-center">
                    <div className="w-16 h-16 rounded-full bg-primary/20 border border-primary/40 flex items-center justify-center">
                      <Music className="w-8 h-8 text-primary" />
                    </div>
                  </div>
                </div>
              </div>

              {/* Music Metadata */}
              <div className="space-y-1">
                <h2 className="text-2xl font-bold tracking-tight text-white">{currentTrack.title}</h2>
                <p className="text-muted-foreground text-sm font-medium">{currentTrack.artist}</p>
              </div>

              {/* Simulated Equalizer bars */}
              <div className="h-8 flex items-end gap-1 px-4">
                {Array.from({ length: 18 }).map((_, i) => (
                  <div
                    key={i}
                    className="w-1.5 bg-primary/70 rounded-full transition-all duration-300"
                    style={{
                      height: isPlaying ? `${Math.floor(Math.random() * 24) + 6}px` : '4px',
                      transitionDelay: `${i * 30}ms`
                    }}
                  />
                ))}
              </div>

              {/* Player Controls */}
              <div className="w-full flex flex-col items-center space-y-4">
                <Button
                  onClick={handlePlayPause}
                  className="w-20 h-20 rounded-full bg-primary text-primary-foreground hover:bg-primary/90 flex items-center justify-center shadow-lg shadow-primary/20 hover:scale-105 transition-all"
                  aria-label={isPlaying ? 'Pausar' : 'Ouvir Rádio'}
                >
                  {isPlaying ? <Pause className="w-10 h-10 fill-current" /> : <Play className="w-10 h-10 fill-current ml-1" />}
                </Button>

                {/* Volume Bar */}
                <div className="w-full max-w-xs flex items-center gap-3 pt-2">
                  <button onClick={toggleMute} className="text-muted-foreground hover:text-white transition-colors">
                    {isMuted ? <VolumeX className="w-5 h-5" /> : <Volume2 className="w-5 h-5" />}
                  </button>
                  <Slider
                    value={[isMuted ? 0 : volume]}
                    max={100}
                    step={1}
                    onValueChange={handleVolumeChange}
                    className="flex-1"
                  />
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Social actions */}
          <div className="flex justify-between items-center text-sm text-muted-foreground px-1">
            <span>{listenerCount} ouvintes sintonizados</span>
            <Button variant="ghost" size="sm" className="hover:text-white" onClick={handleShare}>
              <Share2 className="w-4 h-4 mr-2" />
              Compartilhar rádio
            </Button>
          </div>
        </div>

        {/* Right Side: Program Schedule & Message Form */}
        <div className="flex flex-col space-y-6 justify-center">
          {/* Program schedule card */}
          <Card className="border-white/5 bg-slate-900/40 backdrop-blur-md">
            <CardContent className="p-6 space-y-4">
              <h3 className="font-semibold text-white flex items-center gap-2">
                <Clock className="w-4 h-4 text-primary" />
                Programação Hoje
              </h3>
              <div className="space-y-3">
                {programToday.map((p, index) => (
                  <div key={index} className="flex justify-between items-center border-b border-white/5 pb-2 last:border-0 last:pb-0">
                    <div className="flex items-center gap-3">
                      <span className="text-xs font-mono text-primary bg-primary/10 px-2 py-0.5 rounded">
                        {p.time}
                      </span>
                      <p className="text-sm font-medium text-white">{p.title}</p>
                    </div>
                    <p className="text-xs text-muted-foreground">{p.host}</p>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {/* Interactive message card */}
          <Card className="border-white/5 bg-slate-900/40 backdrop-blur-md">
            <CardContent className="p-6 space-y-4">
              <h3 className="font-semibold text-white flex items-center gap-2">
                <MessageSquare className="w-4 h-4 text-primary" />
                Fale com a Rádio
              </h3>
              <p className="text-xs text-muted-foreground">
                Mande seu alô para o locutor, peça sua música favorita e participe da programação!
              </p>
              <form onSubmit={handleSendMessage} className="space-y-3">
                <div className="space-y-1">
                  <Label htmlFor="chatName">Seu Nome</Label>
                  <Input
                    id="chatName"
                    value={chatName}
                    onChange={(e) => setChatName(e.target.value)}
                    placeholder="Ex: Will Santos"
                    className="bg-black/20 border-white/5 focus-visible:ring-primary"
                    required
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="chatMessage">Sua Mensagem ou Pedido de Música</Label>
                  <Input
                    id="chatMessage"
                    value={chatMessage}
                    onChange={(e) => setChatMessage(e.target.value)}
                    placeholder="Ex: Toca flowers da Miley Cyrus!"
                    className="bg-black/20 border-white/5 focus-visible:ring-primary"
                    required
                  />
                </div>
                <Button type="submit" className="w-full gap-2" disabled={isSending}>
                  {isSending ? (
                    'Enviando...'
                  ) : (
                    <>
                      <Send className="w-4 h-4" />
                      Enviar Mensagem
                    </>
                  )}
                </Button>
              </form>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}
