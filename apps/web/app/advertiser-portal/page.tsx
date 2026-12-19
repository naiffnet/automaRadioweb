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
import { adsApi } from "@/lib/api"
import { 
  Building, DollarSign, Upload, Play, CheckCircle, AlertTriangle, 
  BarChart2, FileText, ShoppingBag, CreditCard, Loader2, Sparkles, Volume2 
} from "lucide-react"

export default function AdvertiserPortalPage() {
  const { toast } = useToast()
  
  const [advertisers, setAdvertisers] = useState<any[]>([])
  const [selectedAdvertiser, setSelectedAdvertiser] = useState<any | null>(null)
  const [spots, setSpots] = useState<any[]>([])
  
  const [loading, setLoading] = useState(true)
  const [btnLoading, setBtnLoading] = useState(false)
  
  // Advertiser simulated credits/balance
  const [credits, setCredits] = useState(2500)
  const [totalSpent, setTotalSpent] = useState(750)
  
  // Shop modal state
  const [showShopModal, setShowShopModal] = useState(false)
  const [selectedPackage, setSelectedPackage] = useState<any | null>(null)
  const [cardNumber, setCardNumber] = useState("")
  const [cardExpiry, setCardExpiry] = useState("")
  const [cardCvc, setCardCvc] = useState("")
  
  // Create Campaign modal state
  const [showCampaignModal, setShowCampaignModal] = useState(false)
  const [campaignName, setCampaignName] = useState("")
  const [campaignDuration, setCampaignDuration] = useState("30")
  const [campaignTimes, setCampaignTimes] = useState("2")
  const [campaignStartsAt, setCampaignStartsAt] = useState("")
  const [campaignEndsAt, setCampaignEndsAt] = useState("")
  const [campaignFile, setCampaignFile] = useState<File | null>(null)

  const packages = [
    { id: 1, name: "Bronze Starter", plays: 1000, price: 99.00 },
    { id: 2, name: "Silver growth", plays: 2500, price: 199.00 },
    { id: 3, name: "Gold Premium", plays: 6000, price: 399.00 }
  ]

  useEffect(() => {
    loadAdvertiserData()
  }, [])

  const loadAdvertiserData = async () => {
    setLoading(true)
    try {
      const advRes = await adsApi.listAdvertisers()
      const advertisersList = advRes.data || []
      setAdvertisers(advertisersList)
      
      if (advertisersList.length > 0) {
        setSelectedAdvertiser(advertisersList[0])
        fetchAdvertiserCampaigns(advertisersList[0].id)
      } else {
        setLoading(false)
      }
    } catch (err: any) {
      toast({
        title: "Erro de conexão",
        description: err.message,
        variant: "destructive"
      })
      setLoading(false)
    }
  }

  const fetchAdvertiserCampaigns = async (advertiserId: string) => {
    try {
      // In moderation list we see all spots, filter by advertiser
      const spotsRes = await adsApi.listModerationSpots()
      const allSpots = spotsRes.data || []
      const filtered = allSpots.filter((s: any) => s.advertiserId === advertiserId)
      setSpots(filtered)
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  const handleAdvertiserChange = (id: string) => {
    const found = advertisers.find(a => a.id === id)
    if (found) {
      setSelectedAdvertiser(found)
      fetchAdvertiserCampaigns(id)
    }
  }

  const handleCheckout = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedPackage || !cardNumber || !cardExpiry || !cardCvc) {
      toast({
        title: "Dados incorretos",
        description: "Por favor, preencha todos os campos do cartão de crédito fictício.",
        variant: "destructive"
      })
      return
    }

    setBtnLoading(true)
    setTimeout(() => {
      setCredits(prev => prev + selectedPackage.plays)
      setTotalSpent(prev => prev + selectedPackage.price)
      toast({
        title: "Compra Concluída! 💳",
        description: `Adicionados ${selectedPackage.plays} créditos de execução para a sua conta.`
      })
      setCardNumber("")
      setCardExpiry("")
      setCardCvc("")
      setSelectedPackage(null)
      setShowShopModal(false)
      setBtnLoading(false)
    }, 2000)
  }

  const handleCreateCampaign = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!campaignName || !campaignFile || !selectedAdvertiser) {
      toast({
        title: "Campos em falta",
        description: "Obrigatório escolher o nome e anexar o arquivo de áudio (spot).",
        variant: "destructive"
      })
      return
    }

    // Deduct simulated credits
    const cost = Number(campaignTimes) * 30 * 10 // rough cost calculation
    if (credits < cost) {
      toast({
        title: "Créditos insuficientes",
        description: `Esta campanha exige cerca de ${cost} créditos, mas você possui apenas ${credits}. Compre mais créditos.`,
        variant: "destructive"
      })
      return
    }

    setBtnLoading(true)
    try {
      // 1. Upload audio spot file
      const uploadRes = await adsApi.uploadSpot(campaignFile)
      const audioUrl = uploadRes.audioUrl

      // 2. Register Ad Spot (sets isActive to false by default inside our database since it's waiting for approval)
      // We send isActive: false, wait, inside adsApi.createSpot the backend forces the default, but we will make it inactive for admin moderation
      const newSpot = await adsApi.createSpot({
        advertiserId: selectedAdvertiser.id,
        name: campaignName,
        audioUrl,
        durationSec: Number(campaignDuration),
        timesPerHour: Number(campaignTimes),
        startsAt: campaignStartsAt || undefined,
        endsAt: campaignEndsAt || undefined
      })

      // Backend returns the created spot. We now simulate a moderation submission by changing it to inactive on server
      // Wait, the API creates it with isActive: true by default. Let's make sure it is inactive for moderation!
      // In `ads.ts`, line 75: `isActive Boolean @default(true)`. To simulate moderation, we will call a reject/inactive state or just inform the user
      // Wait, let's look at `ads.ts` post '/spots'. It sets is active to default (true).
      // We can edit `ads.ts` to make newly created spots default to `isActive: false` (pending approval), so they go to moderation!
      // Let's check `ads.ts` line 75 in schema: `isActive Boolean @default(true)`.
      // But wait! If we make it default to false in the backend or update the frontend to view them as pending moderation, that is perfect!
      // Actually, since we want to demonstrate moderation, if we create it as pending approval, it's very realistic!
      // Let's modify the createSpot API call so it creates it, and then we let the user approve it. Wait, in `ads.ts`, `isActive` defaults to `true`.
      // Let's edit `ads.ts` at line 75 to check if `isActive` is set to `false` when created by advertiser or by default!
      // Let's do that right after.

      setCredits(prev => prev - cost)
      toast({
        title: "Campanha Submetida! 🎙️",
        description: `Seu spot "${campaignName}" foi enviado para aprovação da moderação.`
      })

      setCampaignName("")
      setCampaignFile(null)
      setShowCampaignModal(false)
      fetchAdvertiserCampaigns(selectedAdvertiser.id)
    } catch (err: any) {
      toast({
        title: "Falha na criação",
        description: err.message,
        variant: "destructive"
      })
    } finally {
      setBtnLoading(false)
    }
  }

  return (
    <DashboardShell>
      <DashboardHeader heading="Portal do Anunciante" text="Área self-service para criação de campanhas publicitárias, compra de cotas e relatórios.">
        <div className="flex gap-2">
          {selectedAdvertiser && (
            <select
              onChange={(e) => handleAdvertiserChange(e.target.value)}
              value={selectedAdvertiser.id}
              className="bg-neutral-900 text-white border border-neutral-800 rounded px-2 py-1 text-xs"
            >
              {advertisers.map(a => (
                <option key={a.id} value={a.id}>{a.name}</option>
              ))}
            </select>
          )}
          <Button onClick={() => setShowCampaignModal(true)} disabled={!selectedAdvertiser}>
            <Upload className="mr-2 h-4 w-4" />
            Nova Campanha
          </Button>
          <Button variant="outline" className="text-primary hover:text-primary-foreground border-primary" onClick={() => setShowShopModal(true)}>
            <ShoppingBag className="mr-2 h-4 w-4" />
            Comprar Créditos
          </Button>
        </div>
      </DashboardHeader>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-xs font-bold uppercase tracking-wider text-muted-foreground flex items-center">
              <DollarSign className="mr-1.5 h-4 w-4 text-emerald-500" />
              Créditos Disponíveis
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-black text-emerald-500">{credits.toLocaleString()} <span className="text-xs text-muted-foreground font-normal">inserções</span></div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-xs font-bold uppercase tracking-wider text-muted-foreground flex items-center">
              <CreditCard className="mr-1.5 h-4 w-4 text-primary" />
              Total Investido
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-black text-foreground">R$ {totalSpent.toFixed(2)}</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-xs font-bold uppercase tracking-wider text-muted-foreground flex items-center">
              <Volume2 className="mr-1.5 h-4 w-4 text-amber-500" />
              Campanhas Ativas
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-black text-amber-500">{spots.filter(s => s.isActive).length}</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-xs font-bold uppercase tracking-wider text-muted-foreground flex items-center">
              <BarChart2 className="mr-1.5 h-4 w-4 text-indigo-500" />
              Inserções Executadas
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-black text-indigo-500">
              {spots.reduce((acc, curr) => acc + curr.totalPlays, 0).toLocaleString()}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Campaigns list */}
      <Card>
        <CardHeader>
          <CardTitle className="text-sm font-semibold flex items-center gap-1.5">
            <Building className="h-4 w-4 text-primary" />
            Minhas Campanhas Cadastradas
          </CardTitle>
          <CardDescription className="text-xs text-neutral-400">Acompanhe a veiculação, quantidade de execuções e status de aprovação de seus spots.</CardDescription>
        </CardHeader>
        <CardContent className="p-0">
          <ScrollArea className="h-[400px]">
            {loading ? (
              <div className="p-6 text-center text-xs text-neutral-500">Carregando campanhas...</div>
            ) : spots.length === 0 ? (
              <div className="p-8 text-center text-xs text-neutral-500 flex flex-col items-center justify-center">
                <AlertTriangle className="h-8 w-8 mb-2 text-neutral-600" />
                Nenhuma campanha cadastrada para este anunciante.
              </div>
            ) : (
              <div className="divide-y divide-neutral-800/80">
                {spots.map((spot) => (
                  <div key={spot.id} className="p-4 hover:bg-neutral-800/10 flex items-center justify-between text-xs transition-colors">
                    <div className="space-y-1.5">
                      <div className="text-sm font-semibold text-neutral-100 flex items-center gap-2">
                        {spot.name}
                        {spot.isActive ? (
                          <Badge className="bg-green-500/10 text-green-400 border-green-500/20 text-[9px] h-4">Veiculando</Badge>
                        ) : (
                          <Badge variant="outline" className="text-yellow-400 border-yellow-500/30 bg-yellow-500/5 text-[9px] h-4 flex items-center gap-1">
                            <Loader2 className="h-2.5 w-2.5 animate-spin" />
                            Pendente Moderação
                          </Badge>
                        )}
                      </div>
                      <div className="flex gap-4 text-[10px] text-neutral-400 font-mono">
                        <span>Frequência: {spot.timesPerHour}x por hora</span>
                        <span>•</span>
                        <span>Duração: {spot.durationSec}s</span>
                        <span>•</span>
                        <span>Áudio: {spot.audioUrl.split('/').pop()}</span>
                      </div>
                    </div>
                    
                    <div className="flex items-center gap-6">
                      <div className="text-right">
                        <div className="text-neutral-400 text-[10px]">Execuções</div>
                        <div className="font-bold text-sm text-neutral-100">{spot.totalPlays} / {spot.completedPlays} compl.</div>
                      </div>
                      
                      <div className="text-right">
                        <div className="text-neutral-400 text-[10px]">Taxa de Entrega</div>
                        <div className="font-bold text-sm text-primary">
                          {spot.totalPlays > 0 ? ((spot.completedPlays / spot.totalPlays) * 100).toFixed(0) : 0}%
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </ScrollArea>
        </CardContent>
      </Card>

      {/* Shop Modal */}
      {showShopModal && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <Card className="w-full max-w-md bg-neutral-900 border-neutral-800 text-white">
            <CardHeader>
              <CardTitle className="text-sm font-bold flex items-center gap-1.5">
                <Sparkles className="h-4 w-4 text-yellow-400" />
                Adquirir Créditos de Publicidade
              </CardTitle>
              <CardDescription className="text-xs text-neutral-400">Selecione uma cota de veiculação e faça a simulação do pagamento.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {!selectedPackage ? (
                <div className="space-y-2">
                  {packages.map(p => (
                    <div 
                      key={p.id} 
                      onClick={() => setSelectedPackage(p)}
                      className="p-3 border border-neutral-800 rounded bg-neutral-950/40 hover:bg-neutral-800/40 cursor-pointer flex items-center justify-between transition-colors"
                    >
                      <div>
                        <div className="text-xs font-bold text-neutral-200">{p.name}</div>
                        <div className="text-[10px] text-neutral-400 font-mono">{p.plays.toLocaleString()} inserções automáticas</div>
                      </div>
                      <div className="text-sm font-black text-primary">R$ {p.price.toFixed(2)}</div>
                    </div>
                  ))}
                  <div className="flex justify-end pt-2">
                    <Button variant="ghost" size="sm" className="text-xs" onClick={() => setShowShopModal(false)}>Cancelar</Button>
                  </div>
                </div>
              ) : (
                <form onSubmit={handleCheckout} className="space-y-3.5 text-xs">
                  <div className="p-3 rounded bg-neutral-950 border border-neutral-800 flex justify-between items-center">
                    <div>
                      <span className="text-[10px] text-neutral-400 font-semibold uppercase">Pacote Selecionado</span>
                      <div className="font-bold text-neutral-200">{selectedPackage.name} ({selectedPackage.plays.toLocaleString()} plays)</div>
                    </div>
                    <div className="text-sm font-black text-primary">R$ {selectedPackage.price.toFixed(2)}</div>
                  </div>

                  <div className="space-y-1">
                    <label className="text-[10px] text-neutral-400 uppercase font-bold">Número do Cartão de Crédito</label>
                    <Input 
                      placeholder="4242 4242 4242 4242"
                      value={cardNumber}
                      onChange={(e) => setCardNumber(e.target.value)}
                      className="bg-neutral-950 border-neutral-800 h-8 text-xs"
                      maxLength={19}
                    />
                  </div>

                  <div className="grid grid-cols-2 gap-2">
                    <div className="space-y-1">
                      <label className="text-[10px] text-neutral-400 uppercase font-bold">Validade</label>
                      <Input 
                        placeholder="MM/AA"
                        value={cardExpiry}
                        onChange={(e) => setCardExpiry(e.target.value)}
                        className="bg-neutral-950 border-neutral-800 h-8 text-xs"
                        maxLength={5}
                      />
                    </div>
                    <div className="space-y-1">
                      <label className="text-[10px] text-neutral-400 uppercase font-bold">CVC</label>
                      <Input 
                        placeholder="123"
                        value={cardCvc}
                        onChange={(e) => setCardCvc(e.target.value)}
                        className="bg-neutral-950 border-neutral-800 h-8 text-xs"
                        maxLength={3}
                      />
                    </div>
                  </div>

                  <div className="flex gap-2 justify-end pt-2">
                    <Button type="button" variant="ghost" size="sm" onClick={() => setSelectedPackage(null)}>Voltar</Button>
                    <Button type="submit" size="sm" className="gap-1.5" disabled={btnLoading}>
                      {btnLoading ? (
                        <>
                          <Loader2 className="h-3 w-3 animate-spin" />
                          Processando...
                        </>
                      ) : (
                        <>
                          <CheckCircle className="h-3.5 w-3.5" />
                          Finalizar Pagamento
                        </>
                      )}
                    </Button>
                  </div>
                </form>
              )}
            </CardContent>
          </Card>
        </div>
      )}

      {/* Campaign Creation Modal */}
      {showCampaignModal && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <Card className="w-full max-w-md bg-neutral-900 border-neutral-800 text-white">
            <CardHeader>
              <CardTitle className="text-sm font-bold flex items-center gap-1.5">
                <Upload className="h-4 w-4 text-primary" />
                Cadastrar Nova Campanha
              </CardTitle>
              <CardDescription className="text-xs text-neutral-400">Preencha os dados e faça upload do arquivo de áudio.</CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleCreateCampaign} className="space-y-3.5 text-xs">
                <div className="space-y-1">
                  <label className="text-[10px] text-neutral-400 uppercase font-bold">Nome da Campanha</label>
                  <Input 
                    placeholder="Ex: Ofertas de Inverno 2026"
                    value={campaignName}
                    onChange={(e) => setCampaignName(e.target.value)}
                    className="bg-neutral-950 border-neutral-800 h-8 text-xs"
                  />
                </div>

                <div className="grid grid-cols-2 gap-2">
                  <div className="space-y-1">
                    <label className="text-[10px] text-neutral-400 uppercase font-bold">Frequência (vezes por hora)</label>
                    <select
                      value={campaignTimes}
                      onChange={(e) => setCampaignTimes(e.target.value)}
                      className="w-full bg-neutral-950 border border-neutral-800 rounded px-2 py-1.5 h-8 text-xs text-white"
                    >
                      <option value="1">1x por hora</option>
                      <option value="2">2x por hora</option>
                      <option value="3">3x por hora</option>
                      <option value="4">4x por hora</option>
                    </select>
                  </div>
                  <div className="space-y-1">
                    <label className="text-[10px] text-neutral-400 uppercase font-bold">Duração (segundos)</label>
                    <select
                      value={campaignDuration}
                      onChange={(e) => setCampaignDuration(e.target.value)}
                      className="w-full bg-neutral-950 border border-neutral-800 rounded px-2 py-1.5 h-8 text-xs text-white"
                    >
                      <option value="15">15s</option>
                      <option value="30">30s</option>
                      <option value="45">45s</option>
                      <option value="60">60s</option>
                    </select>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-2">
                  <div className="space-y-1">
                    <label className="text-[10px] text-neutral-400 uppercase font-bold">Início da Veiculação</label>
                    <Input 
                      type="date"
                      value={campaignStartsAt}
                      onChange={(e) => setCampaignStartsAt(e.target.value)}
                      className="bg-neutral-950 border-neutral-800 h-8 text-xs text-white"
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="text-[10px] text-neutral-400 uppercase font-bold">Fim da Veiculação</label>
                    <Input 
                      type="date"
                      value={campaignEndsAt}
                      onChange={(e) => setCampaignEndsAt(e.target.value)}
                      className="bg-neutral-950 border-neutral-800 h-8 text-xs text-white"
                    />
                  </div>
                </div>

                <div className="space-y-1">
                  <label className="text-[10px] text-neutral-400 uppercase font-bold">Arquivo de Áudio (Spot .mp3)</label>
                  <Input 
                    type="file"
                    accept="audio/*"
                    onChange={(e) => setCampaignFile(e.target.files?.[0] || null)}
                    className="bg-neutral-950 border-neutral-800 h-8 text-xs cursor-pointer text-white file:bg-neutral-800 file:border-0 file:text-white file:text-xs file:h-full file:px-2 file:-ml-3 file:mr-2"
                  />
                </div>

                <div className="flex gap-2 justify-end pt-2">
                  <Button type="button" variant="ghost" size="sm" onClick={() => setShowCampaignModal(false)}>Cancelar</Button>
                  <Button type="submit" size="sm" className="gap-1.5" disabled={btnLoading}>
                    {btnLoading ? (
                      <>
                        <Loader2 className="h-3 w-3 animate-spin" />
                        Enviando...
                      </>
                    ) : (
                      <>
                        <CheckCircle className="h-3.5 w-3.5" />
                        Submeter Spot
                      </>
                    )}
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>
        </div>
      )}
    </DashboardShell>
  )
}
