"use client"

import React, { useEffect, useState } from "react"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Button } from "@/components/ui/button"
import { Label } from "@/components/ui/label"
import { Input } from "@/components/ui/input"
import { Progress } from "@/components/ui/progress"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import {
  Edit,
  Trash2,
  Clock,
  DollarSign,
  Building,
  Tag,
  PlusCircle,
  Download,
  Calendar,
  Volume2,
  BarChart4,
  Loader2,
  CheckCircle,
  Play,
} from "lucide-react"
import { adsApi } from "@/lib/api"
import { useToast } from "@/hooks/use-toast"

export function AdvertisingDashboard() {
  const { toast } = useToast()
  
  const [advertisers, setAdvertisers] = useState<any[]>([])
  const [spots, setSpots] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [btnLoading, setBtnLoading] = useState(false)

  // Dialog controls
  const [showAdvertiserDialog, setShowAdvertiserDialog] = useState(false)
  const [showSpotDialog, setShowSpotDialog] = useState(false)
  const [showReportDialog, setShowReportDialog] = useState(false)

  // Selected Campaign for report
  const [selectedSpot, setSelectedSpot] = useState<any | null>(null)
  const [reportData, setReportData] = useState<any | null>(null)

  // New Advertiser state
  const [advName, setAdvName] = useState("")
  const [advCnpj, setAdvCnpj] = useState("")
  const [advEmail, setAdvEmail] = useState("")
  const [advPhone, setAdvPhone] = useState("")

  // New Spot state
  const [spotName, setSpotName] = useState("")
  const [spotAdvertiserId, setSpotAdvertiserId] = useState("")
  const [spotDuration, setSpotDuration] = useState("30")
  const [spotTimesPerHour, setSpotTimesPerHour] = useState("2")
  const [spotStartsAt, setSpotStartsAt] = useState("")
  const [spotEndsAt, setSpotEndsAt] = useState("")
  const [spotFile, setSpotFile] = useState<File | null>(null)

  const loadData = async () => {
    setLoading(true)
    try {
      const [advRes, spotsRes] = await Promise.all([
        adsApi.listAdvertisers(),
        adsApi.listModerationSpots(),
      ])
      setAdvertisers(advRes.data || [])
      setSpots(spotsRes.data || [])
    } catch (err) {
      console.error("Erro ao carregar dados de anúncios:", err)
      toast({
        title: "Erro de Conexão",
        description: "Não foi possível carregar as campanhas do servidor.",
        variant: "destructive",
      })
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [])

  const handleCreateAdvertiser = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!advName) return
    setBtnLoading(true)
    try {
      await adsApi.createAdvertiser({
        name: advName,
        cnpj: advCnpj,
        email: advEmail,
        phone: advPhone,
      })
      toast({
        title: "Anunciante Criado",
        description: `O anunciante "${advName}" foi registrado com sucesso.`,
      })
      // Clear and reload
      setAdvName("")
      setAdvCnpj("")
      setAdvEmail("")
      setAdvPhone("")
      setShowAdvertiserDialog(false)
      loadData()
    } catch (err: any) {
      toast({
        title: "Erro ao criar",
        description: err.message || "Erro interno do servidor.",
        variant: "destructive",
      })
    } finally {
      setBtnLoading(false)
    }
  }

  const handleCreateSpot = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!spotName || !spotAdvertiserId) {
      toast({
        title: "Campos obrigatórios",
        description: "Preencha o nome da campanha e selecione um anunciante.",
        variant: "destructive",
      })
      return
    }

    setBtnLoading(true)
    try {
      let audioUrl = "/uploads/ads/default-spot.mp3"

      if (spotFile) {
        const uploadRes = await adsApi.uploadSpot(spotFile)
        audioUrl = uploadRes.audioUrl
      }

      await adsApi.createSpot({
        name: spotName,
        advertiserId: spotAdvertiserId,
        audioUrl,
        durationSec: parseInt(spotDuration),
        timesPerHour: parseInt(spotTimesPerHour),
        startsAt: spotStartsAt || undefined,
        endsAt: spotEndsAt || undefined,
      })

      toast({
        title: "Campanha Registrada",
        description: `O spot "${spotName}" foi agendado com sucesso.`,
      })

      // Reset
      setSpotName("")
      setSpotAdvertiserId("")
      setSpotDuration("30")
      setSpotTimesPerHour("2")
      setSpotStartsAt("")
      setSpotEndsAt("")
      setSpotFile(null)
      setShowSpotDialog(false)
      loadData()
    } catch (err: any) {
      toast({
        title: "Erro ao criar spot",
        description: err.message || "Falha na gravação do spot.",
        variant: "destructive",
      })
    } finally {
      setBtnLoading(false)
    }
  }

  const handleViewReport = async (spot: any) => {
    setSelectedSpot(spot)
    setShowReportDialog(true)
    try {
      const res = await adsApi.getReport(spot.id)
      setReportData(res.report)
    } catch (err) {
      console.error(err)
    }
  }

  const handleManualPlay = async (spotId: string) => {
    try {
      await adsApi.recordPlayed(spotId, true)
      toast({
        title: "Play Registrado",
        description: "Reprodução da inserção contabilizada manualmente.",
      })
      loadData()
    } catch (err) {}
  }

  const handleApproveSpot = async (id: string) => {
    try {
      await adsApi.approveSpot(id)
      toast({
        title: "Spot Aprovado",
        description: "A inserção foi habilitada para veiculação automática.",
      })
      loadData()
    } catch (err: any) {
      toast({
        title: "Erro ao aprovar",
        description: err.message,
        variant: "destructive"
      })
    }
  }

  const handleRejectSpot = async (id: string) => {
    if (!confirm("Tem certeza que deseja reprovar e excluir esta campanha?")) return
    try {
      await adsApi.rejectSpot(id)
      toast({
        title: "Spot Reprovado",
        description: "A campanha foi excluída com sucesso.",
      })
      loadData()
    } catch (err: any) {
      toast({
        title: "Erro ao reprovar",
        description: err.message,
        variant: "destructive"
      })
    }
  }

  const getCompletionPercent = (spot: any) => {
    // Arbitrary target for demo or calculate based on date range & timesPerHour
    const target = 100
    const pct = Math.min((spot.completedPlays / target) * 100, 100)
    return Math.round(pct)
  }

  const printReport = () => {
    window.print()
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 pb-4 border-b border-border/40 print:hidden">
        <div className="space-y-1">
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-foreground font-heading">
            Inserções Publicitárias
          </h1>
          <p className="text-sm sm:text-base text-muted-foreground">
            Gerencie anunciantes, campanhas e veiculação de spots comerciais.
          </p>
        </div>
        <div className="flex items-center space-x-2">
          <Button variant="outline" onClick={() => setShowAdvertiserDialog(true)}>
            <Building className="mr-2 h-4 w-4" />
            Novo Anunciante
          </Button>
          <Button onClick={() => setShowSpotDialog(true)}>
            <PlusCircle className="mr-2 h-4 w-4" />
            Nova Campanha
          </Button>
        </div>
      </div>

      <Tabs defaultValue="campaigns" className="space-y-4 print:hidden">
        <TabsList>
          <TabsTrigger value="campaigns">Campanhas Ativas</TabsTrigger>
          <TabsTrigger value="moderation">Moderação de Spots</TabsTrigger>
          <TabsTrigger value="advertisers">Anunciantes</TabsTrigger>
        </TabsList>

        {/* Tab 1: Campaigns list */}
        <TabsContent value="campaigns">
          <Card>
            <CardHeader className="py-4">
              <CardTitle className="text-base font-semibold">Campanhas Publicitárias</CardTitle>
              <CardDescription>
                Lista de spots vinculados aos anunciantes e agendados no motor de áudio.
              </CardDescription>
            </CardHeader>
            <CardContent className="p-0">
              <ScrollArea className="h-[550px]">
                {loading ? (
                  <div className="flex items-center justify-center py-20">
                    <Loader2 className="h-8 w-8 animate-spin text-primary" />
                  </div>
                ) : spots.filter((s: any) => s.isActive).length === 0 ? (
                  <div className="text-center py-20 text-muted-foreground">
                    Nenhum spot publicitário cadastrado ou ativo.
                  </div>
                ) : (
                  <div className="divide-y">
                    {spots.filter((s: any) => s.isActive).map((spot) => (
                      <div
                        key={spot.id}
                        className="grid grid-cols-[1.5fr_1fr_120px_1fr_120px] items-center p-4 hover:bg-muted/30 transition-colors"
                      >
                        {/* Title / Advertiser */}
                        <div>
                          <h4 className="font-semibold text-sm flex items-center gap-1.5">
                            <Volume2 className="h-4 w-4 text-primary" />
                            {spot.name}
                          </h4>
                          <span className="text-xs text-muted-foreground flex items-center gap-1 mt-0.5">
                            <Building className="h-3 w-3" />
                            {spot.advertiser?.name || "Anunciante Avulso"}
                          </span>
                        </div>

                        {/* Timing Schedule */}
                        <div className="text-xs text-muted-foreground space-y-1">
                          <span className="flex items-center gap-1">
                            <Clock className="h-3 w-3" />
                            {spot.timesPerHour}x por hora
                          </span>
                          <span className="flex items-center gap-1 text-[10px]" suppressHydrationWarning>
                            <Calendar className="h-3 w-3" />
                            {spot.startsAt
                              ? new Date(spot.startsAt).toLocaleDateString()
                              : "Vigência Contínua"}
                          </span>
                        </div>

                        {/* Duration */}
                        <div className="text-sm font-medium">{spot.durationSec}s</div>

                        {/* Progress */}
                        <div className="pr-4 space-y-1.5">
                          <div className="flex justify-between text-xs font-semibold">
                            <span>Vendas/Metas</span>
                            <span>{spot.completedPlays} plays</span>
                          </div>
                          <Progress value={getCompletionPercent(spot)} className="h-2" />
                        </div>

                        {/* Actions */}
                        <div className="flex justify-end space-x-1">
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => handleViewReport(spot)}
                            className="h-8"
                          >
                            <BarChart4 className="h-3.5 w-3.5 mr-1" />
                            Métricas
                          </Button>
                          <Button
                            variant="ghost"
                            size="icon"
                            onClick={() => handleManualPlay(spot.id)}
                            title="Simular exibição da inserção"
                            className="h-8 w-8 text-green-500 hover:text-green-600 hover:bg-green-500/10"
                          >
                            <CheckCircle className="h-4 w-4" />
                          </Button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </ScrollArea>
            </CardContent>
          </Card>
        </TabsContent>

        {/* Tab: Moderation */}
        <TabsContent value="moderation">
          <Card>
            <CardHeader className="py-4">
              <CardTitle className="text-base font-semibold">Moderação de Spots Publicitários</CardTitle>
              <CardDescription>
                Revise e aprove spots enviados via portal do anunciante antes de veicularem na programação automática.
              </CardDescription>
            </CardHeader>
            <CardContent className="p-0">
              <ScrollArea className="h-[550px]">
                {loading ? (
                  <div className="flex items-center justify-center py-20">
                    <Loader2 className="h-8 w-8 animate-spin text-primary" />
                  </div>
                ) : spots.filter((s: any) => !s.isActive).length === 0 ? (
                  <div className="text-center py-20 text-muted-foreground flex flex-col items-center justify-center">
                    <CheckCircle className="h-10 w-10 text-green-400 mb-2" />
                    Nenhum spot aguardando moderação no momento.
                  </div>
                ) : (
                  <div className="divide-y">
                    {spots.filter((s: any) => !s.isActive).map((spot) => (
                      <div
                        key={spot.id}
                        className="grid grid-cols-[1.5fr_1fr_120px_100px_140px] items-center p-4 hover:bg-muted/30 transition-colors"
                      >
                        {/* Title / Advertiser */}
                        <div>
                          <h4 className="font-semibold text-sm flex items-center gap-1.5">
                            <Volume2 className="h-4 w-4 text-yellow-500" />
                            {spot.name}
                          </h4>
                          <span className="text-xs text-muted-foreground flex items-center gap-1 mt-0.5">
                            <Building className="h-3 w-3" />
                            {spot.advertiser?.name || "Anunciante Fictício"}
                          </span>
                        </div>

                        {/* Timing Schedule */}
                        <div className="text-xs text-muted-foreground space-y-1">
                          <span className="flex items-center gap-1">
                            <Clock className="h-3 w-3" />
                            {spot.timesPerHour}x por hora
                          </span>
                          <span className="flex items-center gap-1 text-[10px]" suppressHydrationWarning>
                            <Calendar className="h-3 w-3" />
                            {spot.startsAt
                              ? new Date(spot.startsAt).toLocaleDateString()
                              : "Vigência Contínua"}
                          </span>
                        </div>

                        {/* Duration */}
                        <div className="text-sm font-medium">{spot.durationSec}s</div>

                        {/* Listen preview player */}
                        <div>
                          <Button
                            variant="ghost"
                            size="icon"
                            title="Ouvir spot"
                            onClick={() => {
                              const audio = new Audio(spot.audioUrl)
                              audio.volume = 0.5
                              audio.play()
                            }}
                            className="h-8 w-8 text-primary hover:bg-primary/10"
                          >
                            <Play className="h-4 w-4" />
                          </Button>
                        </div>

                        {/* Actions: Approve / Reject */}
                        <div className="flex space-x-2">
                          <Button
                            variant="default"
                            size="sm"
                            onClick={() => handleApproveSpot(spot.id)}
                            className="bg-green-600 hover:bg-green-700 h-8 text-xs font-semibold"
                          >
                            Aprovar
                          </Button>
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => handleRejectSpot(spot.id)}
                            className="border-red-500 text-red-500 hover:bg-red-500/10 h-8 text-xs font-semibold"
                          >
                            Recusar
                          </Button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </ScrollArea>
            </CardContent>
          </Card>
        </TabsContent>

        {/* Tab 2: Advertisers list */}
        <TabsContent value="advertisers">
          <Card>
            <CardHeader className="py-4">
              <CardTitle className="text-base font-semibold">Cadastro de Anunciantes</CardTitle>
              <CardDescription>Gerenciamento de marcas e contatos dos patrocinadores da rádio.</CardDescription>
            </CardHeader>
            <CardContent className="p-0">
              <ScrollArea className="h-[550px]">
                {loading ? (
                  <div className="flex items-center justify-center py-20">
                    <Loader2 className="h-8 w-8 animate-spin text-primary" />
                  </div>
                ) : advertisers.length === 0 ? (
                  <div className="text-center py-20 text-muted-foreground">
                    Nenhum anunciante cadastrado.
                  </div>
                ) : (
                  <div className="divide-y">
                    {advertisers.map((adv) => (
                      <div
                        key={adv.id}
                        className="grid grid-cols-[1.5fr_1.2fr_1fr_100px] items-center p-4 hover:bg-muted/30 transition-colors"
                      >
                        <div>
                          <h4 className="font-semibold text-sm flex items-center gap-1.5">
                            <Building className="h-4 w-4 text-zinc-500" />
                            {adv.name}
                          </h4>
                          {adv.cnpj && (
                            <span className="text-[10px] bg-muted px-1.5 py-0.5 rounded text-zinc-500 mt-1 inline-block">
                              CNPJ: {adv.cnpj}
                            </span>
                          )}
                        </div>

                        <div className="text-xs text-muted-foreground">{adv.email || "Sem email"}</div>

                        <div className="text-xs text-muted-foreground">{adv.phone || "Sem telefone"}</div>

                        <div className="text-right">
                          <Badge variant="secondary" className="text-[10px]">
                            {adv._count?.adSpots || 0} campanhas
                          </Badge>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </ScrollArea>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      {/* Dialog: Create Advertiser */}
      <Dialog open={showAdvertiserDialog} onOpenChange={setShowAdvertiserDialog}>
        <DialogContent className="sm:max-w-[425px]">
          <DialogHeader>
            <DialogTitle>Registrar Anunciante</DialogTitle>
            <DialogDescription>Cadastre as informações da empresa patrocinadora.</DialogDescription>
          </DialogHeader>
          <form onSubmit={handleCreateAdvertiser} className="space-y-4 py-2">
            <div className="space-y-1">
              <Label htmlFor="adv-name">Nome da Empresa</Label>
              <Input
                id="adv-name"
                placeholder="Ex: Supermercado Silva"
                value={advName}
                onChange={(e) => setAdvName(e.target.value)}
                required
              />
            </div>
            <div className="space-y-1">
              <Label htmlFor="adv-cnpj">CNPJ (Opcional)</Label>
              <Input
                id="adv-cnpj"
                placeholder="00.000.000/0000-00"
                value={advCnpj}
                onChange={(e) => setAdvCnpj(e.target.value)}
              />
            </div>
            <div className="space-y-1">
              <Label htmlFor="adv-email">E-mail de Contato</Label>
              <Input
                id="adv-email"
                type="email"
                placeholder="marketing@silva.com.br"
                value={advEmail}
                onChange={(e) => setAdvEmail(e.target.value)}
              />
            </div>
            <div className="space-y-1">
              <Label htmlFor="adv-phone">Telefone</Label>
              <Input
                id="adv-phone"
                placeholder="(11) 99999-9999"
                value={advPhone}
                onChange={(e) => setAdvPhone(e.target.value)}
              />
            </div>
            <DialogFooter className="pt-2">
              <Button type="button" variant="outline" onClick={() => setShowAdvertiserDialog(false)}>
                Cancelar
              </Button>
              <Button type="submit" disabled={btnLoading}>
                {btnLoading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                Salvar Anunciante
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      {/* Dialog: Create Spot/Campaign */}
      <Dialog open={showSpotDialog} onOpenChange={setShowSpotDialog}>
        <DialogContent className="sm:max-w-[500px]">
          <DialogHeader>
            <DialogTitle>Agendar Inserção Publicitária</DialogTitle>
            <DialogDescription>
              Insira os detalhes do comercial e a frequência de reprodução automática.
            </DialogDescription>
          </DialogHeader>
          <form onSubmit={handleCreateSpot} className="space-y-4 py-2">
            <div className="space-y-1">
              <Label htmlFor="spot-name">Nome da Campanha</Label>
              <Input
                id="spot-name"
                placeholder="Ex: Ofertas Black Friday"
                value={spotName}
                onChange={(e) => setSpotName(e.target.value)}
                required
              />
            </div>

            <div className="space-y-1">
              <Label htmlFor="spot-adv">Anunciante</Label>
              <Select onValueChange={setSpotAdvertiserId} value={spotAdvertiserId}>
                <SelectTrigger id="spot-adv">
                  <SelectValue placeholder="Selecione o anunciante cadastrado" />
                </SelectTrigger>
                <SelectContent>
                  {advertisers.map((adv) => (
                    <SelectItem key={adv.id} value={adv.id}>
                      {adv.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-1">
                <Label htmlFor="spot-dur">Duração (segundos)</Label>
                <Select onValueChange={setSpotDuration} value={spotDuration}>
                  <SelectTrigger id="spot-dur">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="15">15 seg</SelectItem>
                    <SelectItem value="20">20 seg</SelectItem>
                    <SelectItem value="30">30 seg</SelectItem>
                    <SelectItem value="45">45 seg</SelectItem>
                    <SelectItem value="60">60 seg</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-1">
                <Label htmlFor="spot-freq">Frequência por hora</Label>
                <Input
                  id="spot-freq"
                  type="number"
                  min="1"
                  max="12"
                  value={spotTimesPerHour}
                  onChange={(e) => setSpotTimesPerHour(e.target.value)}
                  required
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-1">
                <Label htmlFor="spot-start">Início da Veiculação</Label>
                <Input
                  id="spot-start"
                  type="date"
                  value={spotStartsAt}
                  onChange={(e) => setSpotStartsAt(e.target.value)}
                />
              </div>
              <div className="space-y-1">
                <Label htmlFor="spot-end">Término</Label>
                <Input
                  id="spot-end"
                  type="date"
                  value={spotEndsAt}
                  onChange={(e) => setSpotEndsAt(e.target.value)}
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="spot-file">Arquivo de Áudio (.mp3)</Label>
              <Input
                id="spot-file"
                type="file"
                accept="audio/mpeg,audio/mp3"
                onChange={(e) => setSpotFile(e.target.files?.[0] || null)}
              />
              <span className="text-[10px] text-muted-foreground block">
                Escolha o comercial de áudio. Se vazio, uma demonstração padrão será usada.
              </span>
            </div>

            <DialogFooter className="pt-2">
              <Button type="button" variant="outline" onClick={() => setShowSpotDialog(false)}>
                Cancelar
              </Button>
              <Button type="submit" disabled={btnLoading}>
                {btnLoading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                Agendar Campanha
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      {/* Dialog: Report Campaign / Printable version */}
      <Dialog open={showReportDialog} onOpenChange={setShowReportDialog}>
        <DialogContent className="sm:max-w-[650px] p-6 max-h-[90vh] overflow-y-auto print:max-h-none print:overflow-visible print:border-none print:shadow-none">
          <DialogHeader className="border-b pb-4 print:pb-2">
            <DialogTitle className="flex justify-between items-center text-lg">
              <span>Relatório Analítico de Campanha</span>
              <Button size="sm" variant="outline" onClick={printReport} className="print:hidden">
                <Download className="mr-1.5 h-4 w-4" />
                Imprimir / PDF
              </Button>
            </DialogTitle>
            <DialogDescription className="print:text-black">
              Métricas consolidadas de reproduções do spot publicitário.
            </DialogDescription>
          </DialogHeader>

          {selectedSpot && (
            <div className="py-4 space-y-6 print:py-0 print:space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <h5 className="text-xs font-semibold text-muted-foreground uppercase print:text-zinc-600">Campanha</h5>
                  <p className="font-bold text-sm text-foreground print:text-black">{selectedSpot.name}</p>
                </div>
                <div>
                  <h5 className="text-xs font-semibold text-muted-foreground uppercase print:text-zinc-600">Anunciante</h5>
                  <p className="font-semibold text-sm text-foreground print:text-black">
                    {selectedSpot.advertiser?.name || "Anunciante Avulso"}
                  </p>
                </div>
              </div>

              <div className="grid grid-cols-4 gap-4 bg-muted/40 p-4 rounded-lg border print:bg-white print:border-zinc-300">
                <div className="text-center border-r last:border-r-0 print:border-zinc-200">
                  <span className="text-[10px] text-muted-foreground uppercase block">Duração</span>
                  <span className="text-base font-bold text-foreground print:text-black">{selectedSpot.durationSec}s</span>
                </div>
                <div className="text-center border-r last:border-r-0 print:border-zinc-200">
                  <span className="text-[10px] text-muted-foreground uppercase block">Vezes/Hora</span>
                  <span className="text-base font-bold text-foreground print:text-black">{selectedSpot.timesPerHour}x</span>
                </div>
                <div className="text-center border-r last:border-r-0 print:border-zinc-200">
                  <span className="text-[10px] text-muted-foreground uppercase block">Plays Contados</span>
                  <span className="text-base font-bold text-foreground print:text-black">
                    {reportData?.totalPlays || selectedSpot.totalPlays}
                  </span>
                </div>
                <div className="text-center">
                  <span className="text-[10px] text-muted-foreground uppercase block">Completions</span>
                  <span className="text-base font-bold text-green-600 print:text-green-700">
                    {reportData?.completionRate || "0%"}
                  </span>
                </div>
              </div>

              {/* Graphic container */}
              <div>
                <h5 className="text-xs font-semibold text-muted-foreground uppercase mb-3 print:text-zinc-600">
                  Distribuição de Exibições por Período
                </h5>
                <div className="h-[120px] flex items-end justify-between px-4 bg-zinc-950 p-3 rounded-lg print:bg-white print:border print:border-zinc-300">
                  {[24, 38, 45, 62, 54, 72, 85].map((val, idx) => (
                    <div key={idx} className="flex flex-col items-center w-[10%]">
                      <span className="text-[8px] text-zinc-400 mb-1 print:text-zinc-600">{val}</span>
                      <div
                        className="bg-primary rounded-t-sm w-full print:bg-zinc-700"
                        style={{ height: `${(val / 90) * 80}px` }}
                      />
                      <span className="text-[8px] text-zinc-500 mt-1 uppercase print:text-zinc-600">
                        {["Seg", "Ter", "Qua", "Qui", "Sex", "Sab", "Dom"][idx]}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Estimate and financial value */}
              <div className="grid grid-cols-2 gap-4 border-t pt-4 print:border-zinc-200">
                <div className="space-y-1">
                  <h5 className="text-xs font-semibold text-muted-foreground uppercase print:text-zinc-600">Alcance Estimado</h5>
                  <p className="text-lg font-bold text-foreground print:text-black">
                    ~{(reportData?.estimatedReach || selectedSpot.totalPlays * 10).toLocaleString()} ouvintes únicos
                  </p>
                </div>
                <div className="space-y-1 text-right">
                  <h5 className="text-xs font-semibold text-muted-foreground uppercase print:text-zinc-600">Venda Estimada</h5>
                  <p className="text-lg font-bold text-green-600 print:text-green-700 flex items-center justify-end">
                    <DollarSign className="h-4 w-4" />
                    R$ {((reportData?.totalPlays || selectedSpot.totalPlays) * 2.5).toFixed(2)}
                  </p>
                </div>
              </div>
            </div>
          )}

          <DialogFooter className="print:hidden">
            <Button variant="outline" onClick={() => setShowReportDialog(false)}>
              Fechar Relatório
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}
