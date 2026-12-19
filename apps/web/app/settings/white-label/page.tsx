"use client"

import { useState, useEffect } from "react"
import { DashboardHeader } from "@/components/dashboard/dashboard-header"
import { DashboardShell } from "@/components/dashboard/dashboard-shell"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Badge } from "@/components/ui/badge"
import { Separator } from "@/components/ui/separator"
import { useToast } from "@/hooks/use-toast"
import { radioApi } from "@/lib/api"
import { 
  Sliders, Paintbrush, Globe, EyeOff, Save, Loader2, Sparkles, AlertCircle 
} from "lucide-react"

export default function WhiteLabelPage() {
  const { toast } = useToast()
  
  const [loading, setLoading] = useState(true)
  const [btnLoading, setBtnLoading] = useState(false)
  const [radio, setRadio] = useState<any | null>(null)
  
  // Customization fields
  const [primaryColor, setPrimaryColor] = useState("#3b82f6")
  const [customDomain, setCustomDomain] = useState("")
  const [hideRadioHubLogo, setHideRadioHubLogo] = useState(false)

  useEffect(() => {
    loadRadioSettings()
  }, [])

  const loadRadioSettings = async () => {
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
        setPrimaryColor(radioData.primaryColor || "#3b82f6")
        setCustomDomain(radioData.domain || "")
        // Let's assume description or another field stores logo visibility metadata for this demonstration
        setHideRadioHubLogo(radioData.description?.includes("HIDE_BRANDING") || false)
      }
    } catch (e) {
      toast({
        title: "Erro ao carregar",
        description: "Não foi possível carregar configurações da rádio.",
        variant: "destructive"
      })
    } finally {
      setLoading(false)
    }
  }

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!radio) return

    if (radio.plan === "STARTER") {
      toast({
        title: "Plano incompatível",
        description: "Recursos de customização e White-Label exigem plano Pro ou superior.",
        variant: "destructive"
      })
      return
    }

    setBtnLoading(true)
    try {
      const desc = hideRadioHubLogo ? "HIDE_BRANDING" : "SHOW_BRANDING"
      await radioApi.update(radio.id, {
        primaryColor,
        domain: customDomain || null,
        description: desc
      })

      toast({
        title: "Configurações Salvas! 🎨",
        description: "As alterações de marca foram aplicadas com sucesso."
      })
      loadRadioSettings()
    } catch (err: any) {
      toast({
        title: "Erro ao salvar",
        description: err.message,
        variant: "destructive"
      })
    } finally {
      setBtnLoading(false)
    }
  }

  const isStarter = radio?.plan === "STARTER"

  return (
    <DashboardShell>
      <DashboardHeader heading="Customização White-Label" text="Remova a marca do RadioHub, configure domínio próprio e personalize as cores públicas da rádio.">
        <div className="flex gap-2">
          {radio && (
            <Badge className={isStarter ? "bg-yellow-500/10 text-yellow-400 border-yellow-500/20" : "bg-green-500/10 text-green-400 border-green-500/20"}>
              {isStarter ? "Upgrade Recomendado" : "Disponível"}
            </Badge>
          )}
        </div>
      </DashboardHeader>

      <div className="max-w-xl">
        <form onSubmit={handleSave} className="space-y-4">
          <Card className="relative overflow-hidden">
            {isStarter && (
              <div className="absolute inset-0 bg-background/80 backdrop-blur-[2px] z-10 flex flex-col items-center justify-center p-6 text-center">
                <Sparkles className="h-10 w-10 text-amber-500 mb-2" />
                <h4 className="font-bold text-sm text-foreground">Recurso White-Label Bloqueado</h4>
                <p className="text-xs text-muted-foreground max-w-xs mt-1 mb-4">A customização de marca, domínios próprios e remoção de créditos são exclusivos do plano **Pro Streamer**.</p>
                <Button size="sm" type="button" onClick={() => window.location.href = '/settings/billing'}>Fazer Upgrade</Button>
              </div>
            )}

            <CardHeader className="pb-3 border-b">
              <CardTitle className="text-sm font-semibold flex items-center gap-1.5 text-foreground">
                <Sliders className="h-4 w-4 text-primary" />
                Configurações Visuais
              </CardTitle>
            </CardHeader>
            
            <CardContent className="pt-4 space-y-4 text-xs">
              
              {/* Primary Color Picker */}
              <div className="space-y-1.5">
                <label className="text-[10px] text-muted-foreground uppercase font-bold flex items-center gap-1">
                  <Paintbrush className="h-3 w-3" />
                  Cor do Tema Principal
                </label>
                <div className="flex gap-2 items-center">
                  <input 
                    type="color" 
                    value={primaryColor} 
                    onChange={(e) => setPrimaryColor(e.target.value)}
                    className="h-10 w-10 border rounded cursor-pointer bg-background"
                  />
                  <Input 
                    value={primaryColor}
                    onChange={(e) => setPrimaryColor(e.target.value)}
                    className="h-10 font-mono"
                  />
                </div>
                <p className="text-[10px] text-muted-foreground">Cor utilizada em botões, destaques e componentes do seu player público de ouvintes.</p>
              </div>

              <Separator />

              {/* Hide Branding option */}
              <div className="flex items-center justify-between pt-1">
                <div className="space-y-0.5">
                  <label className="text-[10px] text-muted-foreground uppercase font-bold flex items-center gap-1">
                    <EyeOff className="h-3 w-3" />
                    Ocultar Marca "RadioHub"
                  </label>
                  <p className="text-[10px] text-muted-foreground">Oculte as menções, banners e rodapés do RadioHub no painel e player público.</p>
                </div>
                <input 
                  type="checkbox" 
                  checked={hideRadioHubLogo}
                  onChange={(e) => setHideRadioHubLogo(e.target.checked)}
                  className="rounded border-input text-primary h-4.5 w-4.5 cursor-pointer"
                />
              </div>

              <Separator />

              {/* Custom Domain mapping */}
              <div className="space-y-1.5">
                <label className="text-[10px] text-muted-foreground uppercase font-bold flex items-center gap-1">
                  <Globe className="h-3 w-3" />
                  Domínio Personalizado
                </label>
                <Input 
                  placeholder="Ex: radio.meusite.com"
                  value={customDomain}
                  onChange={(e) => setCustomDomain(e.target.value)}
                  className="h-10"
                />
                <div className="flex items-start gap-1 text-[10px] text-muted-foreground mt-1">
                  <AlertCircle className="h-3.5 w-3.5 flex-shrink-0 mt-0.5" />
                  <span>Aponte a entrada CNAME do seu domínio para `cname.radiohub.com.br` nos servidores DNS de sua preferência (ex: Cloudflare).</span>
                </div>
              </div>

              <Button type="submit" className="w-full h-9 font-semibold text-xs gap-1.5 pt-1" disabled={btnLoading}>
                {btnLoading ? (
                  <>
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    Salvando configurações...
                  </>
                ) : (
                  <>
                    <Save className="h-4 w-4" />
                    Salvar Alterações
                  </>
                )}
              </Button>

            </CardContent>
          </Card>
        </form>
      </div>
    </DashboardShell>
  )
}
