"use client"

import { useState, useEffect } from "react"
import { useRouter } from "next/navigation"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Badge } from "@/components/ui/badge"
import { Separator } from "@/components/ui/separator"
import { useToast } from "@/hooks/use-toast"
import { radioApi } from "@/lib/api"
import { 
  Sparkles, Radio, Image as ImageIcon, CreditCard, ArrowRight, ArrowLeft, 
  CheckCircle, Loader2, Play, Music, Volume2, ShieldCheck 
} from "lucide-react"

export default function OnboardingPage() {
  const router = useRouter()
  const { toast } = useToast()
  
  const [step, setStep] = useState(1)
  const [loading, setLoading] = useState(false)
  const [radioId, setRadioId] = useState<string>("")
  
  // Form fields
  const [radioName, setRadioName] = useState("")
  const [radioSlug, setRadioSlug] = useState("")
  const [logoFile, setLogoFile] = useState<File | null>(null)
  const [logoPreview, setLogoPreview] = useState<string>("")
  const [selectedPlan, setSelectedPlan] = useState<string>("STARTER")

  useEffect(() => {
    // Try to get active radioId from token or user info
    const token = localStorage.getItem("radiohub_token")
    if (!token) {
      router.push("/login")
      return
    }
    // Decode radioId from token roughly or fetch it from a default
    // We can find the current radio through query
    fetchCurrentRadio()
  }, [])

  const fetchCurrentRadio = async () => {
    try {
      // Find my profile which has radioId
      const profileResponse = await fetch(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:3001/api/v1'}/auth/me`, {
        headers: { Authorization: `Bearer ${localStorage.getItem("radiohub_token")}` }
      })
      if (!profileResponse.ok) throw new Error()
      const profile = await profileResponse.json()
      if (profile.radioId) {
        setRadioId(profile.radioId)
        const radio = await radioApi.get(profile.radioId)
        setRadioName(radio.name || "")
        setRadioSlug(radio.slug || "")
        if (radio.logo) setLogoPreview(radio.logo)
        if (radio.plan) setSelectedPlan(radio.plan)
      }
    } catch (e) {
      console.error("Failed to load user radio id")
    }
  }

  const handleNameChange = (name: string) => {
    setRadioName(name)
    const slug = name
      .toLowerCase()
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .replace(/[^a-z0-9\s-]/g, '')
      .replace(/\s+/g, '-')
      .replace(/-+/g, '-')
      .trim()
    setRadioSlug(slug)
  }

  const handleLogoUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) {
      setLogoFile(file)
      setLogoPreview(URL.createObjectURL(file))
    }
  }

  const handleFinish = async () => {
    setLoading(true)
    try {
      if (!radioId) {
        toast({
          title: "Erro de Configuração",
          description: "Rádio não identificada para o usuário.",
          variant: "destructive"
        })
        return
      }

      // 1. Upload Logo if selected
      let finalLogoUrl = logoPreview
      if (logoFile) {
        const uploadRes = await radioApi.uploadLogo(logoFile)
        finalLogoUrl = uploadRes.logoUrl
      }

      // 2. Update Radio Profile
      await radioApi.update(radioId, {
        name: radioName,
        plan: selectedPlan,
        logo: finalLogoUrl
      })

      toast({
        title: "Configuração Concluída! 🎉",
        description: `Seja bem-vindo ao RadioHub! Sua rádio "${radioName}" está online.`
      })

      // Redirect to main panel
      router.push("/")
    } catch (err: any) {
      toast({
        title: "Erro na configuração",
        description: err.message,
        variant: "destructive"
      })
    } finally {
      setLoading(false)
    }
  }

  const plans = [
    {
      id: "STARTER",
      name: "Starter Play",
      price: "R$ 49",
      period: "/mês",
      storage: "50 MB",
      listeners: "20",
      features: ["Qualidade 128kbps", "1 Locutor de IA", "2 Membros da equipe", "Suporte Standard"]
    },
    {
      id: "PRO",
      name: "Pro Streamer",
      price: "R$ 149",
      period: "/mês",
      storage: "5 GB",
      listeners: "200",
      features: ["Qualidade 320kbps", "Locutores de IA Ilimitados", "10 Membros da equipe", "Suporte Prioritário", "Remover Marca RadioHub", "API de Desenvolvedor"]
    },
    {
      id: "ENTERPRISE",
      name: "Enterprise Max",
      price: "R$ 499",
      period: "/mês",
      storage: "Ilimitado",
      listeners: "Ilimitados",
      features: ["Qualidade High-Fi", "Locutores de IA Ilimitados", "Membros Ilimitados", "Gerente de Conta Dedicado", "Webhooks & Integrações", "SLA Garantido"]
    }
  ]

  return (
    <div className="min-h-screen bg-black text-white flex flex-col items-center justify-center p-4 relative overflow-hidden">
      {/* Background gradients */}
      <div className="absolute top-1/4 left-1/4 w-[300px] h-[300px] bg-primary/20 rounded-full blur-[100px] -z-10" />
      <div className="absolute bottom-1/4 right-1/4 w-[400px] h-[400px] bg-purple-500/10 rounded-full blur-[120px] -z-10" />

      {/* Header logo */}
      <div className="flex items-center gap-2 mb-8 select-none">
        <div className="h-10 w-10 rounded-xl bg-gradient-to-tr from-primary to-purple-600 flex items-center justify-center shadow-lg shadow-primary/20">
          <Radio className="h-5 w-5 text-white" />
        </div>
        <span className="text-xl font-black tracking-tight bg-gradient-to-r from-white via-neutral-200 to-neutral-500 bg-clip-text text-transparent">RadioHub SaaS</span>
      </div>

      <Card className="w-full max-w-xl bg-neutral-900/80 border-neutral-800 backdrop-blur-md text-white shadow-2xl relative">
        <div className="h-1 w-full bg-neutral-800 rounded-t-xl overflow-hidden absolute top-0 left-0">
          <div 
            className="h-full bg-gradient-to-r from-primary to-purple-600 transition-all duration-300"
            style={{ width: `${(step / 3) * 100}%` }}
          />
        </div>

        <CardHeader className="pt-8">
          <CardTitle className="text-xl font-bold flex items-center justify-between">
            <span>Passo {step} de 3</span>
            <Badge className="bg-primary/25 text-primary border-primary/20 text-[10px]">Onboarding</Badge>
          </CardTitle>
          <CardDescription className="text-xs text-neutral-400 mt-1">
            {step === 1 && "Defina a identidade de marca da sua estação de rádio."}
            {step === 2 && "Dê um toque profissional adicionando a logomarca da rádio."}
            {step === 3 && "Selecione o plano de cotas de áudio e veiculação para seu modelo de negócio."}
          </CardDescription>
        </CardHeader>

        <CardContent className="pt-2">
          
          {/* Step 1: Branding */}
          {step === 1 && (
            <div className="space-y-4">
              <div className="space-y-2">
                <label className="text-xs font-bold text-neutral-300 uppercase tracking-wider">Nome da Rádio</label>
                <Input 
                  placeholder="Ex: Rádio Mix FM"
                  value={radioName}
                  onChange={(e) => handleNameChange(e.target.value)}
                  className="bg-neutral-950 border-neutral-800 text-neutral-100 text-sm h-11"
                />
              </div>

              <div className="space-y-2">
                <label className="text-xs font-bold text-neutral-300 uppercase tracking-wider">Slug de Acesso Público</label>
                <div className="relative">
                  <span className="absolute left-3 top-3 text-neutral-500 text-sm">radiohub.com.br/</span>
                  <Input 
                    placeholder="radio-mix-fm"
                    value={radioSlug}
                    disabled
                    className="bg-neutral-950 border-neutral-800 text-neutral-400 text-sm h-11 pl-[118px]"
                  />
                </div>
                <p className="text-[10px] text-neutral-500">Este será o endereço público que seus ouvintes utilizarão para acessar o player da rádio.</p>
              </div>
            </div>
          )}

          {/* Step 2: Logo */}
          {step === 2 && (
            <div className="space-y-4 flex flex-col items-center">
              <div className="relative h-32 w-32 rounded-2xl bg-neutral-950 border border-neutral-800 flex items-center justify-center overflow-hidden group">
                {logoPreview ? (
                  <img src={logoPreview} alt="Logo Preview" className="h-full w-full object-cover" />
                ) : (
                  <ImageIcon className="h-10 w-10 text-neutral-600" />
                )}
                <div className="absolute inset-0 bg-black/60 opacity-0 group-hover:opacity-100 flex items-center justify-center transition-opacity cursor-pointer">
                  <span className="text-[10px] font-bold text-neutral-200">Alterar Logo</span>
                </div>
              </div>

              <div className="w-full max-w-sm">
                <Input 
                  type="file" 
                  accept="image/*" 
                  onChange={handleLogoUpload}
                  className="bg-neutral-950 border-neutral-800 text-neutral-300 text-xs h-10 file:bg-neutral-800 file:border-0 file:text-white file:text-xs file:h-full file:px-3 file:-ml-3 file:mr-2 cursor-pointer"
                />
                <p className="text-[10px] text-neutral-500 text-center mt-2">Formatos sugeridos: PNG ou JPG com fundo transparente (quadrado de 512x512px).</p>
              </div>
            </div>
          )}

          {/* Step 3: Plan selection */}
          {step === 3 && (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              {plans.map(p => (
                <div 
                  key={p.id}
                  onClick={() => setSelectedPlan(p.id)}
                  className={`
                    p-4 rounded-xl border cursor-pointer transition-all flex flex-col justify-between text-xs
                    ${selectedPlan === p.id 
                      ? 'bg-primary/10 border-primary shadow-lg shadow-primary/5 ring-1 ring-primary' 
                      : 'bg-neutral-950/40 border-neutral-800/80 hover:bg-neutral-800/20'
                    }
                  `}
                >
                  <div>
                    <div className="font-extrabold text-neutral-100 flex items-center justify-between">
                      {p.name}
                      {p.id === 'PRO' && <Sparkles className="h-3.5 w-3.5 text-yellow-400 fill-yellow-400" />}
                    </div>
                    <div className="mt-2 flex items-baseline">
                      <span className="text-xl font-black text-neutral-100">{p.price}</span>
                      <span className="text-neutral-500 text-[10px]">{p.period}</span>
                    </div>

                    <Separator className="my-2.5 bg-neutral-800/60" />

                    <ul className="space-y-1.5 text-[10px] text-neutral-300">
                      <li className="flex items-center gap-1 font-semibold text-neutral-400">
                        <Music className="h-3 w-3 text-primary" />
                        {p.storage} Armazenamento
                      </li>
                      <li className="flex items-center gap-1 font-semibold text-neutral-400">
                        <Volume2 className="h-3 w-3 text-purple-400" />
                        {p.listeners} Ouvintes Simultâneos
                      </li>
                      {p.features.map((f, i) => (
                        <li key={i} className="flex items-center gap-1">
                          <CheckCircle className="h-3 w-3 text-green-500 flex-shrink-0" />
                          {f}
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Navigation Controls */}
          <div className="flex justify-between items-center mt-8 pt-4 border-t border-neutral-800/60">
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setStep(prev => prev - 1)}
              disabled={step === 1 || loading}
              className="text-xs"
            >
              <ArrowLeft className="mr-1.5 h-4 w-4" />
              Voltar
            </Button>

            {step < 3 ? (
              <Button
                size="sm"
                onClick={() => setStep(prev => prev + 1)}
                disabled={step === 1 && !radioName.trim()}
                className="text-xs"
              >
                Continuar
                <ArrowRight className="ml-1.5 h-4 w-4" />
              </Button>
            ) : (
              <Button
                size="sm"
                onClick={handleFinish}
                disabled={loading}
                className="text-xs bg-gradient-to-r from-primary to-purple-600 hover:from-primary/90 hover:to-purple-600/90 text-white gap-1.5"
              >
                {loading ? (
                  <>
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    Finalizando...
                  </>
                ) : (
                  <>
                    <ShieldCheck className="h-4 w-4" />
                    Finalizar Configuração
                  </>
                )}
              </Button>
            )}
          </div>

        </CardContent>
      </Card>
    </div>
  )
}
