'use client'

import React, { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import { DashboardHeader } from '@/components/dashboard/dashboard-header'
import { DashboardShell } from '@/components/dashboard/dashboard-shell'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { ScrollArea } from '@/components/ui/scroll-area'
import {
  PlusCircle,
  Search,
  Filter,
  Music,
  Play,
  MoreHorizontal,
  Clock,
  Tag,
  User,
  Loader2,
  Trash2,
  AlertCircle,
} from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { useAuth } from '@/hooks/use-auth'
import { tracksApi } from '@/lib/api'
import { useToast } from '@/hooks/use-toast'

export default function MusicLibraryPage() {
  const { isAuthenticated, isLoading: authLoading } = useAuth()
  const router = useRouter()
  const { toast } = useToast()

  const [tracks, setTracks] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)

  // Redirect if not authenticated
  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      router.push('/login')
    }
  }, [isAuthenticated, authLoading, router])

  // Fetch tracks from API
  const loadTracks = async (querySearch = '') => {
    setLoading(true)
    try {
      const res = await tracksApi.list({ search: querySearch || undefined, page })
      setTracks(Array.isArray(res?.data) ? res.data : [])
    } catch (err) {
      console.error('Error fetching tracks:', err)
      setTracks([])
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (isAuthenticated) {
      loadTracks(search)
    } else if (!authLoading) {
      setLoading(false)
    }
  }, [isAuthenticated, authLoading, page])

  // Trigger search after input changes
  const handleSearchChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value
    setSearch(val)
    loadTracks(val)
  }

  // Format seconds to MM:SS
  const formatDuration = (seconds: number) => {
    if (!seconds) return '0:00'
    const m = Math.floor(seconds / 60)
    const s = seconds % 60
    return `${m}:${s.toString().padStart(2, '0')}`
  }

  // Handle delete track
  const handleDeleteTrack = async (id: string) => {
    if (!confirm('Deseja realmente remover esta música da biblioteca?')) return

    try {
      await tracksApi.delete(id)
      toast({
        title: 'Música removida',
        description: 'A música foi removida com sucesso da biblioteca.',
      })
      loadTracks(search)
    } catch (err) {
      toast({
        title: 'Erro ao remover',
        description: 'Não foi possível remover a música no momento.',
        variant: 'destructive',
      })
    }
  }

  // Handle simulate play
  const handlePlayTrack = async (id: string) => {
    try {
      await tracksApi.markPlayed(id)
      toast({
        title: 'Simulação de execução',
        description: 'Execução da música foi registrada nas estatísticas.',
      })
      loadTracks(search)
    } catch (err) {}
  }

  if (authLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    )
  }

  return (
    <DashboardShell>
      <DashboardHeader heading="Biblioteca Musical" text="Gerencie sua coleção de músicas de forma real.">
        <div className="flex space-x-2">
          {/* Simple hidden file input trigger for file upload */}
          <Button onClick={() => alert('Para fazer upload de músicas, use a área de arrastar-e-soltar no Estúdio ao Vivo, que realiza o processamento real no banco de dados local.')}>
            <PlusCircle className="mr-2 h-4 w-4" />
            Adicionar Músicas
          </Button>
        </div>
      </DashboardHeader>

      <div className="flex justify-between items-center mb-4">
        <Tabs defaultValue="all">
          <TabsList>
            <TabsTrigger value="all">Todas</TabsTrigger>
            <TabsTrigger value="recent" onClick={() => loadTracks()}>Recentes</TabsTrigger>
          </TabsList>
        </Tabs>

        <div className="flex items-center space-x-2">
          <div className="relative">
            <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
            <Input
              type="search"
              placeholder="Buscar música..."
              className="w-[250px] pl-8"
              value={search}
              onChange={handleSearchChange}
            />
          </div>

          <Button variant="outline" size="icon">
            <Filter className="h-4 w-4" />
          </Button>
        </div>
      </div>

      <Card>
        <CardContent className="p-0">
          <div className="grid grid-cols-[1fr_200px_150px_100px_100px_80px] font-medium p-3 border-b text-sm text-muted-foreground">
            <div>Título / Artista</div>
            <div>Álbum</div>
            <div>Gênero</div>
            <div>Duração</div>
            <div>Execuções</div>
            <div>Ações</div>
          </div>

          <ScrollArea className="h-[600px]">
            {loading ? (
              <div className="flex items-center justify-center py-20">
                <Loader2 className="h-8 w-8 animate-spin text-primary" />
              </div>
            ) : tracks.length === 0 ? (
              <div className="text-center py-20 text-muted-foreground text-sm">
                <AlertCircle className="h-10 w-10 mx-auto mb-2 text-muted-foreground/60" />
                Nenhuma música encontrada na biblioteca.
              </div>
            ) : (
              tracks.map((track) => (
                <div
                  key={track.id}
                  className="grid grid-cols-[1fr_200px_150px_100px_100px_80px] p-3 border-b hover:bg-muted/50 transition-colors text-sm items-center"
                >
                  <div className="flex items-center space-x-3">
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-8 w-8 text-primary"
                      onClick={() => handlePlayTrack(track.id)}
                    >
                      <Play className="h-4 w-4 fill-current" />
                    </Button>
                    <div>
                      <div className="font-semibold text-foreground">{track.title}</div>
                      <div className="text-xs text-muted-foreground flex items-center mt-0.5">
                        <User className="mr-1 h-3 w-3" />
                        {track.artist}
                      </div>
                    </div>
                  </div>

                  <div className="truncate pr-4 text-muted-foreground">
                    {track.album || '—'}
                  </div>

                  <div>
                    <Badge variant="outline" className="flex items-center w-fit">
                      <Tag className="mr-1 h-3 w-3" />
                      {track.genre || 'Geral'}
                    </Badge>
                  </div>

                  <div className="text-muted-foreground flex items-center">
                    <Clock className="mr-1 h-3 w-3" />
                    {formatDuration(track.duration)}
                  </div>

                  <div className="text-muted-foreground pl-2">
                    {track.playCount}
                  </div>

                  <div>
                    <DropdownMenu>
                      <DropdownMenuTrigger asChild>
                        <Button variant="ghost" size="icon" className="h-8 w-8">
                          <MoreHorizontal className="h-4 w-4" />
                        </Button>
                      </DropdownMenuTrigger>
                      <DropdownMenuContent align="end">
                        <DropdownMenuItem onClick={() => handlePlayTrack(track.id)}>
                          <Play className="mr-2 h-4 w-4" />
                          <span>Simular Toque</span>
                        </DropdownMenuItem>
                        <DropdownMenuSeparator />
                        <DropdownMenuItem
                          className="text-destructive hover:bg-destructive/10"
                          onClick={() => handleDeleteTrack(track.id)}
                        >
                          <Trash2 className="mr-2 h-4 w-4" />
                          <span>Excluir</span>
                        </DropdownMenuItem>
                      </DropdownMenuContent>
                    </DropdownMenu>
                  </div>
                </div>
              ))
            )}
          </ScrollArea>
        </CardContent>
      </Card>
    </DashboardShell>
  )
}
