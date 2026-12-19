"use client"

import { useState, useEffect } from "react"
import { DashboardHeader } from "@/components/dashboard/dashboard-header"
import { DashboardShell } from "@/components/dashboard/dashboard-shell"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Badge } from "@/components/ui/badge"
import { Separator } from "@/components/ui/separator"
import { useToast } from "@/hooks/use-toast"
import { playlistApi } from "@/lib/api"
import { cn } from "@/lib/utils"
import { 
  PlusCircle, Music, Search, Filter, Clock, Calendar, 
  BarChart2, Trash2, Save, Sparkles, Settings2, Sliders
} from "lucide-react"

export default function PlaylistsPage() {
  const { toast } = useToast()
  const [playlists, setPlaylists] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [searchQuery, setSearchQuery] = useState("")
  const [selectedPlaylist, setSelectedPlaylist] = useState<any | null>(null)
  
  // New playlist form state
  const [newPlaylistName, setNewPlaylistName] = useState("")
  const [isCreating, setIsCreating] = useState(false)

  // Smart Rules State
  const [useSmartRules, setUseSmartRules] = useState(false)
  const [selectedGenres, setSelectedGenres] = useState<string[]>([])
  const [selectedMoods, setSelectedMoods] = useState<string[]>([])
  const [bpmMin, setBpmMin] = useState<number>(80)
  const [bpmMax, setBpmMax] = useState<number>(140)
  const [energyMin, setEnergyMin] = useState<number>(0.3)
  const [energyMax, setEnergyMax] = useState<number>(0.9)
  const [avoidRecent, setAvoidRecent] = useState<number>(60)

  const availableGenres = ["Pop", "Rock", "Sertanejo", "Funk", "Electronic", "Jazz", "Hip Hop", "Classic"]
  const availableMoods = ["calm", "energetic", "romantic", "dramatic", "happy"]

  useEffect(() => {
    fetchPlaylists()
  }, [])

  const fetchPlaylists = async () => {
    setLoading(true)
    try {
      const data = await playlistApi.list()
      const list = Array.isArray(data) ? data : []
      setPlaylists(list)
      if (list.length > 0 && !selectedPlaylist) {
        loadPlaylistDetails(list[0].id)
      }
    } catch (err: any) {
      setPlaylists([])
      toast({
        title: "Erro ao carregar playlists",
        description: err.message || "Falha na conexão com a API.",
        variant: "destructive"
      })
    } finally {
      setLoading(false)
    }
  }

  const loadPlaylistDetails = async (id: string) => {
    try {
      const playlist = await playlistApi.get(id)
      setSelectedPlaylist(playlist)
      
      // Parse rules
      if (playlist.rules) {
        setUseSmartRules(true)
        try {
          const rules = typeof playlist.rules === 'string' ? JSON.parse(playlist.rules) : playlist.rules
          setSelectedGenres(rules.genres || [])
          setSelectedMoods(rules.moods || [])
          setBpmMin(rules.bpmMin ?? 80)
          setBpmMax(rules.bpmMax ?? 140)
          setEnergyMin(rules.energyMin ?? 0.3)
          setEnergyMax(rules.energyMax ?? 0.9)
          setAvoidRecent(rules.avoidRecentMinutes ?? 60)
        } catch (e) {
          console.error("Rules parsing failed:", e)
        }
      } else {
        setUseSmartRules(false)
        setSelectedGenres([])
        setSelectedMoods([])
        setBpmMin(80)
        setBpmMax(140)
        setEnergyMin(0.3)
        setEnergyMax(0.9)
        setAvoidRecent(60)
      }
    } catch (err: any) {
      toast({
        title: "Erro ao abrir playlist",
        description: err.message,
        variant: "destructive"
      })
    }
  }

  const handleCreatePlaylist = async () => {
    if (!newPlaylistName.trim()) return
    try {
      const created = await playlistApi.create(newPlaylistName)
      toast({
        title: "Playlist criada!",
        description: `"${newPlaylistName}" foi criada com sucesso.`
      })
      setNewPlaylistName("")
      setIsCreating(false)
      fetchPlaylists()
      loadPlaylistDetails(created.id)
    } catch (err: any) {
      toast({
        title: "Erro ao criar",
        description: err.message,
        variant: "destructive"
      })
    }
  }

  const handleSaveRules = async () => {
    if (!selectedPlaylist) return
    try {
      let rulesString = ""
      if (useSmartRules) {
        const rules = {
          genres: selectedGenres,
          moods: selectedMoods,
          bpmMin,
          bpmMax,
          energyMin,
          energyMax,
          avoidRecentMinutes: avoidRecent
        }
        rulesString = JSON.stringify(rules)
      }
      
      await playlistApi.updateRules(selectedPlaylist.id, rulesString)
      toast({
        title: "Regras salvas!",
        description: "As regras inteligentes da playlist foram aplicadas."
      })
      
      // Reload details to get re-compiled tracks
      loadPlaylistDetails(selectedPlaylist.id)
      fetchPlaylists()
    } catch (err: any) {
      toast({
        title: "Erro ao aplicar regras",
        description: err.message,
        variant: "destructive"
      })
    }
  }

  const handleDeletePlaylist = async (id: string) => {
    if (!confirm("Tem certeza que deseja excluir esta playlist?")) return
    try {
      await playlistApi.delete(id)
      toast({
        title: "Playlist excluída",
        description: "A playlist foi removida permanentemente."
      })
      setSelectedPlaylist(null)
      fetchPlaylists()
    } catch (err: any) {
      toast({
        title: "Erro ao excluir",
        description: err.message,
        variant: "destructive"
      })
    }
  }

  const handleGenreToggle = (genre: string) => {
    setSelectedGenres(prev => 
      prev.includes(genre) ? prev.filter(g => g !== genre) : [...prev, genre]
    )
  }

  const handleMoodToggle = (mood: string) => {
    setSelectedMoods(prev => 
      prev.includes(mood) ? prev.filter(m => m !== mood) : [...prev, mood]
    )
  }

  const filteredPlaylists = (Array.isArray(playlists) ? playlists : []).filter(p => 
    p?.name ? p.name.toLowerCase().includes(searchQuery.toLowerCase()) : false
  )

  return (
    <DashboardShell>
      <DashboardHeader heading="Playlists Inteligentes" text="Configure sua programação musical e agende automações comerciais com IA.">
        <div className="flex gap-2">
          {isCreating ? (
            <div className="flex gap-1">
              <Input
                placeholder="Nome da playlist"
                value={newPlaylistName}
                onChange={(e) => setNewPlaylistName(e.target.value)}
                className="h-9 w-44"
              />
              <Button size="sm" className="h-9" onClick={handleCreatePlaylist}>Criar</Button>
              <Button size="sm" variant="outline" className="h-9" onClick={() => setIsCreating(false)}>X</Button>
            </div>
          ) : (
            <Button onClick={() => setIsCreating(true)}>
              <PlusCircle className="mr-2 h-4 w-4" />
              Nova Playlist
            </Button>
          )}
        </div>
      </DashboardHeader>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Left column: List of playlists */}
        <div className="lg:col-span-1 space-y-4">
          <Card>
            <CardHeader className="pb-3 border-b">
              <CardTitle className="text-sm font-semibold flex items-center">
                <Music className="mr-2 h-4 w-4 text-primary" />
                Playlists Ativas ({filteredPlaylists.length})
              </CardTitle>
              <div className="relative mt-2">
                <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
                <Input 
                  type="search" 
                  placeholder="Buscar playlist..." 
                  className="pl-8 h-9" 
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                />
              </div>
            </CardHeader>
            <CardContent className="p-0">
              <ScrollArea className="h-[480px]">
                {loading ? (
                  <div className="p-4 text-center text-xs text-muted-foreground">Carregando...</div>
                ) : filteredPlaylists.length === 0 ? (
                  <div className="p-4 text-center text-xs text-muted-foreground">Nenhuma playlist encontrada.</div>
                ) : (
                  filteredPlaylists.map((playlist) => (
                    <div 
                      key={playlist.id}
                      onClick={() => loadPlaylistDetails(playlist.id)}
                      className={cn(
                        "p-3 border-b cursor-pointer transition-colors hover:bg-muted/50 flex items-center justify-between",
                        selectedPlaylist?.id === playlist.id && "bg-muted/80 border-l-4 border-l-primary font-medium"
                      )}
                    >
                      <div className="space-y-1">
                        <div className="text-sm font-medium text-foreground">{playlist.name}</div>
                        <div className="flex gap-2 text-[10px] text-muted-foreground">
                          <span className="flex items-center gap-0.5">
                            <Clock className="h-3 w-3" />
                            {playlist.rules ? "Smart" : "Manual"}
                          </span>
                          <span>•</span>
                          <span>{playlist._count?.tracks || 0} faixas</span>
                        </div>
                      </div>
                      <Button 
                        variant="ghost" 
                        size="icon" 
                        className="h-7 w-7 text-muted-foreground hover:text-destructive"
                        onClick={(e) => {
                          e.stopPropagation()
                          handleDeletePlaylist(playlist.id)
                        }}
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  ))
                )}
              </ScrollArea>
            </CardContent>
          </Card>
        </div>

        {/* Right Columns: Rules Editor & Track List */}
        <div className="lg:col-span-2 space-y-4">
          {selectedPlaylist ? (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              
              {/* Rules Form */}
              <Card>
                <CardHeader className="pb-3 border-b">
                  <div className="flex items-center justify-between">
                    <div>
                      <CardTitle className="text-sm font-semibold flex items-center gap-1.5 text-foreground">
                        <Settings2 className="h-4 w-4 text-primary" />
                        Regras Inteligentes
                      </CardTitle>
                      <CardDescription className="text-[11px]">Configure os critérios da IA para gerar a programação</CardDescription>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <input 
                        type="checkbox" 
                        id="smart-toggle"
                        checked={useSmartRules}
                        onChange={(e) => setUseSmartRules(e.target.checked)}
                        className="rounded border-input text-primary focus:ring-primary h-4 w-4 cursor-pointer"
                      />
                      <label htmlFor="smart-toggle" className="text-xs font-semibold text-foreground cursor-pointer select-none">Ativar IA</label>
                    </div>
                  </div>
                </CardHeader>
                <CardContent className="pt-4 space-y-4">
                  {useSmartRules ? (
                    <div className="space-y-4 text-xs">
                      
                      {/* Genres picker */}
                      <div className="space-y-1.5">
                        <span className="text-[11px] font-bold uppercase tracking-wider text-muted-foreground">Gêneros Incluídos</span>
                        <div className="flex flex-wrap gap-1.5 mt-1.5">
                          {availableGenres.map(genre => {
                            const isSelected = selectedGenres.includes(genre)
                            return (
                              <Badge 
                                key={genre} 
                                variant={isSelected ? "default" : "outline"}
                                className={cn(
                                  "cursor-pointer text-xs px-2.5 py-1 font-medium transition-all select-none border",
                                  isSelected 
                                    ? "bg-primary text-primary-foreground shadow-sm hover:bg-primary/90 border-transparent" 
                                    : "bg-background text-foreground border-border hover:bg-muted"
                                )}
                                onClick={() => handleGenreToggle(genre)}
                              >
                                {genre}
                              </Badge>
                            )
                          })}
                        </div>
                      </div>

                      {/* Moods picker */}
                      <div className="space-y-1.5">
                        <span className="text-[11px] font-bold uppercase tracking-wider text-muted-foreground">Humor da Programação (Mood)</span>
                        <div className="flex flex-wrap gap-1.5 mt-1.5">
                          {availableMoods.map(mood => {
                            const isSelected = selectedMoods.includes(mood)
                            return (
                              <Badge 
                                key={mood} 
                                variant={isSelected ? "default" : "outline"}
                                className={cn(
                                  "cursor-pointer text-xs px-2.5 py-1 font-medium capitalize transition-all select-none border",
                                  isSelected 
                                    ? "bg-indigo-600 text-white shadow-sm hover:bg-indigo-700 dark:bg-indigo-500 border-transparent" 
                                    : "bg-background text-foreground border-border hover:bg-muted"
                                )}
                                onClick={() => handleMoodToggle(mood)}
                              >
                                {mood}
                              </Badge>
                            )
                          })}
                        </div>
                      </div>

                      {/* Range filters: BPM and Energy */}
                      <div className="grid grid-cols-2 gap-3 pt-1">
                        <div className="space-y-1.5">
                          <span className="text-[11px] font-bold uppercase tracking-wider text-muted-foreground flex items-center justify-between">
                            <span>BPM Mínimo</span>
                            <span className="font-mono text-foreground font-semibold">{bpmMin}</span>
                          </span>
                          <input 
                            type="range" min="60" max="180" step="5"
                            value={bpmMin} onChange={(e) => setBpmMin(Number(e.target.value))}
                            className="w-full accent-primary h-1.5 bg-muted rounded-lg cursor-pointer"
                          />
                        </div>
                        <div className="space-y-1.5">
                          <span className="text-[11px] font-bold uppercase tracking-wider text-muted-foreground flex items-center justify-between">
                            <span>BPM Máximo</span>
                            <span className="font-mono text-foreground font-semibold">{bpmMax}</span>
                          </span>
                          <input 
                            type="range" min="60" max="180" step="5"
                            value={bpmMax} onChange={(e) => setBpmMax(Number(e.target.value))}
                            className="w-full accent-primary h-1.5 bg-muted rounded-lg cursor-pointer"
                          />
                        </div>
                      </div>

                      <div className="grid grid-cols-2 gap-3">
                        <div className="space-y-1.5">
                          <span className="text-[11px] font-bold uppercase tracking-wider text-muted-foreground flex items-center justify-between">
                            <span>Energia Mínima</span>
                            <span className="font-mono text-foreground font-semibold">{(energyMin * 100).toFixed(0)}%</span>
                          </span>
                          <input 
                            type="range" min="0" max="1" step="0.05"
                            value={energyMin} onChange={(e) => setEnergyMin(Number(e.target.value))}
                            className="w-full accent-primary h-1.5 bg-muted rounded-lg cursor-pointer"
                          />
                        </div>
                        <div className="space-y-1.5">
                          <span className="text-[11px] font-bold uppercase tracking-wider text-muted-foreground flex items-center justify-between">
                            <span>Energia Máxima</span>
                            <span className="font-mono text-foreground font-semibold">{(energyMax * 100).toFixed(0)}%</span>
                          </span>
                          <input 
                            type="range" min="0" max="1" step="0.05"
                            value={energyMax} onChange={(e) => setEnergyMax(Number(e.target.value))}
                            className="w-full accent-primary h-1.5 bg-muted rounded-lg cursor-pointer"
                          />
                        </div>
                      </div>

                      {/* History filter */}
                      <div className="space-y-1.5">
                        <span className="text-[11px] font-bold uppercase tracking-wider text-muted-foreground flex justify-between">
                          <span>Evitar Repetição de Música/Artista</span>
                          <span className="font-mono text-primary font-semibold">{avoidRecent} min</span>
                        </span>
                        <input 
                          type="range" min="15" max="180" step="15"
                          value={avoidRecent} onChange={(e) => setAvoidRecent(Number(e.target.value))}
                          className="w-full accent-primary h-1.5 bg-muted rounded-lg cursor-pointer"
                        />
                      </div>
                    </div>
                  ) : (
                    <div className="flex flex-col items-center justify-center h-48 border border-dashed rounded-lg bg-muted/20 text-muted-foreground text-center p-4">
                      <Sliders className="h-8 w-8 mb-2 text-muted-foreground/60" />
                      <p className="text-xs font-semibold text-foreground">Seleção de Faixas Manual</p>
                      <p className="text-[11px] mt-1 text-muted-foreground">Marque "Ativar IA" para compilar músicas dinamicamente com base em filtros inteligentes.</p>
                    </div>
                  )}

                  <Button className="w-full h-9 text-xs gap-1.5 mt-2 font-medium" onClick={handleSaveRules}>
                    <Save className="h-3.5 w-3.5" />
                    Salvar Configurações
                  </Button>
                </CardContent>
              </Card>

              {/* Compilation Preview / Static Tracks */}
              <Card>
                <CardHeader className="pb-3 border-b">
                  <div className="flex items-center justify-between">
                    <div>
                      <CardTitle className="text-sm font-semibold flex items-center gap-1.5 text-foreground">
                        {useSmartRules ? (
                          <>
                            <Sparkles className="h-4 w-4 text-amber-500" />
                            Preview de Faixas Compiladas
                          </>
                        ) : (
                          <>
                            <Music className="h-4 w-4 text-primary" />
                            Lista de Faixas
                          </>
                        )}
                      </CardTitle>
                      <CardDescription className="text-[11px]">
                        {useSmartRules ? "Amostra gerada em tempo real pelas regras" : "Lista estática de músicas associadas"}
                      </CardDescription>
                    </div>
                  </div>
                </CardHeader>
                <CardContent className="p-0">
                  <ScrollArea className="h-[310px]">
                    {!selectedPlaylist.compiledTracks || selectedPlaylist.compiledTracks.length === 0 ? (
                      <div className="p-6 text-center text-xs text-muted-foreground flex flex-col items-center justify-center">
                        <Music className="h-6 w-6 mb-2 text-muted-foreground/50" />
                        Nenhuma música correspondente encontrada no banco local.
                      </div>
                    ) : (
                      selectedPlaylist.compiledTracks.map((track: any, index: number) => (
                        <div key={track.id || index} className="p-2.5 border-b hover:bg-muted/50 flex items-center justify-between text-xs transition-colors">
                          <div className="flex items-center gap-2">
                            <span className="text-[10px] text-muted-foreground font-mono">{(index + 1).toString().padStart(2, '0')}</span>
                            <div className="space-y-0.5">
                              <div className="font-semibold text-foreground">{track.title}</div>
                              <div className="text-[10px] text-muted-foreground">{track.artist}</div>
                            </div>
                          </div>
                          <div className="flex items-center gap-2">
                            {track.genre && (
                              <Badge variant="outline" className="text-[9px] h-4 font-mono">{track.genre}</Badge>
                            )}
                            {track.bpm && (
                              <span className="text-[9px] text-muted-foreground font-mono">{track.bpm} BPM</span>
                            )}
                          </div>
                        </div>
                      ))
                    )}
                  </ScrollArea>
                </CardContent>
              </Card>

            </div>
          ) : (
            <div className="flex flex-col items-center justify-center h-96 border border-dashed rounded-lg bg-muted/20 text-muted-foreground text-center p-6">
              <Music className="h-10 w-10 mb-2 text-muted-foreground/50" />
              <h3 className="text-sm font-semibold text-foreground">Nenhuma playlist selecionada</h3>
              <p className="text-xs text-muted-foreground max-w-sm mt-1">Selecione uma playlist na coluna esquerda para ver seus detalhes e configurar regras de automação comercial por IA.</p>
            </div>
          )}
        </div>

      </div>
    </DashboardShell>
  )
}
