"use client"

import { useState, useEffect } from "react"
import { useRouter, useSearchParams } from "next/navigation"
import { DashboardHeader } from "@/components/dashboard/dashboard-header"
import { DashboardShell } from "@/components/dashboard/dashboard-shell"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Progress } from "@/components/ui/progress"
import { Separator } from "@/components/ui/separator"
import { useToast } from "@/hooks/use-toast"
import { radioApi, billingApi } from "@/lib/api"
import { cn } from "@/lib/utils"
import { 
  CreditCard, ShieldCheck, Sparkles, AlertTriangle, FileText, CheckCircle, 
  HelpCircle, Music, Volume2, Users, Loader2 
} from "lucide-react"

export default function BillingPage() {
  const router = useRouter()
  const searchParams = useSearchParams()
  const { toast } = useToast()

  const [loading, setLoading] = useState(true)
  const [btnLoading, setBtnLoading] = useState(false)
  const [radio, setRadio] = useState<any | null>(null)
  const [storageUsedBytes, setStorageUsedBytes] = useState(0)

  // Simulation checkout modal
  const [showCheckoutModal, setShowCheckoutModal] = useState(false)
  const [selectedPlan, setSelectedPlan] = useState<any | null>(null)
  const [cardNumber, setCardNumber] = useState("")
  const [cardExpiry, setCardExpiry] = useState("")
  const [cardCvc, setCardCvc] = useState("")

  const planConfigs = {
    STARTER: { name: "Starter Play", limitBytes: 50 * 1024 * 1024, maxListeners: 20, maxMembers: 2 },
    PRO: { name: "Pro Streamer", limitBytes: 5 * 1024 * 1024 * 1024, maxListeners: 200, maxMembers: 10 },
    ENTERPRISE: { name: "Enterprise Max", limitBytes: Infinity, maxListeners: Infinity, maxMembers: Infinity }
  }

  const plans = [
    { id: "STARTER", name: "Starter Play", price: 49.00, storage: "50 MB", listeners: "20", color: "text-neutral-400 border-neutral-800" },
    { id: "PRO", name: "Pro Streamer", price: 149.00, storage: "5 GB", listeners: "200", color: "text-primary border-primary bg-primary/5" },
    { id: "ENTERPRISE", name: "Enterprise Max", price: 499.00, storage: "Ilimitado", listeners: "Ilimitados", color: "text-purple-400 border-purple-900" }
  ]

  useEffect(() => {
    loadRadioBilling()
  }, [])

  const loadRadioBilling = async () => {
    setLoading(true)
    try {
      // Find my profile which has radioId
      const profileResponse = await fetch(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:3001/api/v1'}/auth/me`, {
        headers: { Authorization: `Bearer ${localStorage.getItem("radiohub_token")}` }
      })
      if (!profileResponse.ok) throw new Error()
      const profile = await profileResponse.json()
      
      if (profile.radioId) {
        const radioData = await radioApi.get(profile.radioId)
        setRadio(radioData)

        // Fetch stats to get storage usage
        const stats = await radioApi.getStats(profile.radioId)
        // Simulate a size since we don't store bytes inside DB tracks, let's say average 4MB per track
        const trackCount = stats.totalTracks || 0
        setStorageUsedBytes(trackCount * 4 * 1024 * 1024) // 4MB per track
      }
    } catch (e) {
      toast({
        title: "Erro de conexão",
        description: "Não foi possível carregar dados de faturamento.",
        variant: "destructive"
      })
    } finally {
      setLoading(false)
    }
  }

  const handleCheckoutClick = (planId: string) => {
    const plan = plans.find(p => p.id === planId)
    if (plan) {
      setSelectedPlan(plan)
      setShowCheckoutModal(true)
    }
  }

  const handleCompletePayment = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!cardNumber || !cardExpiry || !cardCvc) {
      toast({
        title: "Campos incorretos",
        description: "Por favor, preencha todos os dados fictícios do cartão de crédito.",
        variant: "destructive"
      })
      return
    }

    setBtnLoading(true)
    try {
      // 1. Generate checkout session
      const successUrl = window.location.origin + "/settings/billing?status=success"
      const cancelUrl = window.location.origin + "/settings/billing?status=cancel"
      const checkoutRes = await billingApi.checkout(selectedPlan.id, successUrl, cancelUrl)

      // 2. Simulate standard Stripe webhook dispatcher to our backend simulator
      const webhookRes = await billingApi.webhookSimulator(checkoutRes.id, selectedPlan.id)

      if (webhookRes.success) {
        toast({
          title: "Plano Assinado! 💳✨",
          description: `Sua assinatura foi alterada para "${selectedPlan.name}" com sucesso.`
        })
        setShowCheckoutModal(false)
        setSelectedPlan(null)
        setCardNumber("")
        setCardExpiry("")
        setCardCvc("")
        loadRadioBilling() // refresh state
      }
    } catch (err: any) {
      toast({
        title: "Falha na transação",
        description: err.message,
        variant: "destructive"
      })
    } finally {
      setBtnLoading(false)
    }
  }

  const currentPlan = radio?.plan || "STARTER"
  const currentConfig = planConfigs[currentPlan as keyof typeof planConfigs] || planConfigs.STARTER

  const storageLimit = currentConfig.limitBytes
  const storagePercent = storageLimit === Infinity ? 0 : Math.min((storageUsedBytes / storageLimit) * 100, 100)

  return (
    <DashboardShell>
      <DashboardHeader heading="Faturamento & Assinaturas" text="Gerencie seu plano SaaS, cotas de armazenamento, limites e histórico de faturas.">
        <div className="flex gap-2">
          {radio && (
            <Badge className="bg-primary/20 text-primary border-primary/20 capitalize font-bold text-xs h-7 px-3 flex items-center gap-1.5">
              <ShieldCheck className="h-4 w-4" />
              Plano {currentConfig.name}
            </Badge>
          )}
        </div>
      </DashboardHeader>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Left Column: Plan & Limits Meter */}
        <div className="lg:col-span-1 space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-sm font-semibold flex items-center gap-1.5 text-foreground">
                <CreditCard className="h-4 w-4 text-primary" />
                Assinatura Atual
              </CardTitle>
              <CardDescription className="text-xs">Consumo de recursos contratados de hospedagem</CardDescription>
            </CardHeader>
            <CardContent className="space-y-5">
              {loading ? (
                <div className="py-6 text-center text-xs text-muted-foreground">Calculando consumo...</div>
              ) : (
                <>
                  {/* Storage Limit Meter */}
                  <div className="space-y-1.5 text-xs">
                    <div className="flex justify-between font-medium">
                      <span className="flex items-center gap-1 text-muted-foreground">
                        <Music className="h-3.5 w-3.5" />
                        Hospedagem de Músicas
                      </span>
                      <span className="font-mono text-foreground">
                        {(storageUsedBytes / (1024 * 1024)).toFixed(1)} MB /{" "}
                        {storageLimit === Infinity ? "Ilimitado" : `${(storageLimit / (1024 * 1024)).toFixed(0)} MB`}
                      </span>
                    </div>
                    {storageLimit !== Infinity && (
                      <Progress value={storagePercent} className="h-2" />
                    )}
                  </div>

                  {/* Listeners limit description */}
                  <div className="flex justify-between items-center text-xs border-t pt-3">
                    <span className="flex items-center gap-1 text-muted-foreground">
                      <Volume2 className="h-3.5 w-3.5" />
                      Ouvintes Simultâneos
                    </span>
                    <span className="font-semibold text-foreground">
                      {currentConfig.maxListeners === Infinity ? "Ilimitados" : `${currentConfig.maxListeners} conexões`}
                    </span>
                  </div>

                  {/* Members limit description */}
                  <div className="flex justify-between items-center text-xs border-t pt-3">
                    <span className="flex items-center gap-1 text-muted-foreground">
                      <Users className="h-3.5 w-3.5" />
                      Membros da Equipe
                    </span>
                    <span className="font-semibold text-foreground">
                      {currentConfig.maxMembers === Infinity ? "Ilimitados" : `${currentConfig.maxMembers} usuários`}
                    </span>
                  </div>
                </>
              )}
            </CardContent>
          </Card>

          {/* Fake Invoices List */}
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-semibold flex items-center gap-1.5 text-foreground">
                <FileText className="h-4 w-4 text-muted-foreground" />
                Histórico de Faturas
              </CardTitle>
            </CardHeader>
            <CardContent className="p-0">
              <div className="text-xs divide-y">
                <div className="p-3 flex justify-between items-center hover:bg-muted/50 transition-colors">
                  <div>
                    <div className="font-semibold text-foreground">Mensalidade SaaS — Mix FM</div>
                    <div className="text-[10px] text-muted-foreground font-mono">12/07/2026</div>
                  </div>
                  <Badge className="bg-green-500/10 text-green-600 dark:text-green-400 border-green-500/20 text-[9px] h-4">Pago</Badge>
                </div>
                <div className="p-3 flex justify-between items-center hover:bg-muted/50 transition-colors">
                  <div>
                    <div className="font-semibold text-foreground">Mensalidade SaaS — Mix FM</div>
                    <div className="text-[10px] text-muted-foreground font-mono">12/06/2026</div>
                  </div>
                  <Badge className="bg-green-500/10 text-green-600 dark:text-green-400 border-green-500/20 text-[9px] h-4">Pago</Badge>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Right Columns: Comparison plans */}
        <div className="lg:col-span-2 space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {plans.map((p) => {
              const isActivePlan = radio?.plan === p.id
              return (
                <Card 
                  key={p.id}
                  className={cn(
                    "flex flex-col justify-between transition-all",
                    isActivePlan ? 'border-primary bg-primary/[0.03] ring-2 ring-primary shadow-sm' : ''
                  )}
                >
                  <CardHeader className="pb-3">
                    <div className="flex justify-between items-center">
                      <CardTitle className="text-base font-bold text-foreground">{p.name}</CardTitle>
                      {isActivePlan && (
                        <Badge className="bg-primary/10 text-primary border-primary/30 text-[9px] font-bold">Ativo</Badge>
                      )}
                    </div>
                    <CardDescription className="text-[11px] mt-0.5">Assinatura mensal recorrente</CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="flex items-baseline">
                      <span className="text-2xl font-black text-foreground">R$ {p.price.toFixed(2)}</span>
                      <span className="text-muted-foreground text-[10px] ml-0.5">/mês</span>
                    </div>

                    <Separator />

                    <ul className="space-y-1.5 text-[10px]">
                      <li className="flex items-center gap-1.5 font-semibold text-muted-foreground">
                        <Music className="h-3.5 w-3.5 text-primary" />
                        {p.storage} Armazenamento
                      </li>
                      <li className="flex items-center gap-1.5 font-semibold text-muted-foreground">
                        <Volume2 className="h-3.5 w-3.5 text-indigo-500" />
                        {p.listeners} Ouvintes Simultâneos
                      </li>
                      <li className="flex items-center gap-1.5 text-foreground">
                        <CheckCircle className="h-3.5 w-3.5 text-emerald-500 flex-shrink-0" />
                        {p.id === 'STARTER' ? 'Qualidade 128kbps' : p.id === 'PRO' ? 'Qualidade 320kbps' : 'Qualidade High-Fi'}
                      </li>
                      {p.id !== 'STARTER' && (
                        <li className="flex items-center gap-1.5 text-foreground">
                          <CheckCircle className="h-3.5 w-3.5 text-emerald-500 flex-shrink-0" />
                          Remover logo RadioHub
                        </li>
                      )}
                      {p.id === 'ENTERPRISE' && (
                        <li className="flex items-center gap-1.5 text-foreground">
                          <CheckCircle className="h-3.5 w-3.5 text-emerald-500 flex-shrink-0" />
                          Suporte Técnico SLA
                        </li>
                      )}
                    </ul>

                    {isActivePlan ? (
                      <Button className="w-full h-8 text-xs font-semibold" variant="outline" disabled>
                        Plano Atual
                      </Button>
                    ) : (
                      <Button 
                        className="w-full h-8 text-xs font-semibold" 
                        onClick={() => handleCheckoutClick(p.id)}
                      >
                        Fazer Upgrade
                      </Button>
                    )}
                  </CardContent>
                </Card>
              )
            })}
          </div>
        </div>

      </div>

      {/* Stripe Fictitious Checkout Modal */}
      {showCheckoutModal && selectedPlan && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <Card className="w-full max-w-md">
            <CardHeader>
              <CardTitle className="text-sm font-bold flex items-center gap-1.5">
                <Sparkles className="h-4 w-4 text-yellow-400" />
                Checkout de Assinatura SaaS
              </CardTitle>
              <CardDescription className="text-xs text-neutral-400">Conclua o pagamento simulado para atualizar o plano da sua rádio.</CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleCompletePayment} className="space-y-4 text-xs">
                <div className="p-3 bg-neutral-950 rounded border border-neutral-800 flex justify-between items-center">
                  <div>
                    <span className="text-[10px] text-neutral-400 font-semibold uppercase">Assinatura Selecionada</span>
                    <div className="font-bold text-neutral-200">{selectedPlan.name}</div>
                  </div>
                  <div className="text-sm font-black text-primary">R$ {selectedPlan.price.toFixed(2)}/mês</div>
                </div>

                <div className="space-y-1">
                  <label className="text-[10px] text-neutral-400 uppercase font-bold">Número do Cartão de Crédito</label>
                  <Input 
                    placeholder="4242 4242 4242 4242"
                    value={cardNumber}
                    onChange={(e) => setCardNumber(e.target.value)}
                    className="bg-neutral-950 border-neutral-800 h-9 text-xs"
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
                      className="bg-neutral-950 border-neutral-800 h-9 text-xs"
                      maxLength={5}
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="text-[10px] text-neutral-400 uppercase font-bold">CVC</label>
                    <Input 
                      placeholder="123"
                      value={cardCvc}
                      onChange={(e) => setCardCvc(e.target.value)}
                      className="bg-neutral-950 border-neutral-800 h-9 text-xs"
                      maxLength={3}
                    />
                  </div>
                </div>

                <div className="flex gap-2 justify-end pt-2">
                  <Button type="button" variant="ghost" size="sm" onClick={() => setShowCheckoutModal(false)}>Cancelar</Button>
                  <Button type="submit" size="sm" className="gap-1.5" disabled={btnLoading}>
                    {btnLoading ? (
                      <>
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        Processando assinatura...
                      </>
                    ) : (
                      <>
                        <CheckCircle className="h-3.5 w-3.5" />
                        Ativar Assinatura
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
