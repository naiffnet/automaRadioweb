"use client"

import { useState, useEffect } from "react"
import { DashboardHeader } from "@/components/dashboard/dashboard-header"
import { DashboardShell } from "@/components/dashboard/dashboard-shell"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Separator } from "@/components/ui/separator"
import { Badge } from "@/components/ui/badge"
import { ScrollArea } from "@/components/ui/scroll-area"
import { useToast } from "@/hooks/use-toast"
import { radioApi, developerApi } from "@/lib/api"
import { 
  Key, Globe, Activity, Eye, EyeOff, Copy, RefreshCw, Save, 
  Loader2, CheckCircle2, AlertCircle, FileCode, Check 
} from "lucide-react"

export default function DeveloperPage() {
  const { toast } = useToast()
  
  const [loading, setLoading] = useState(true)
  const [btnLoading, setBtnLoading] = useState(false)
  const [radio, setRadio] = useState<any | null>(null)
  
  // Developer fields
  const [apiKey, setApiKey] = useState("")
  const [showKey, setShowKey] = useState(false)
  const [webhookUrl, setWebhookUrl] = useState("")
  const [webhookActive, setWebhookActive] = useState(false)
  const [subscribedEvents, setSubscribedEvents] = useState<string[]>([])
  
  // Logs list
  const [logs, setLogs] = useState<any[]>([])
  const [selectedLog, setSelectedLog] = useState<any | null>(null)
  
  const availableEvents = [
    { id: "track.started", label: "Música Iniciada (track.started)", desc: "Disparado quando o Liquidsoap inicia a execução de uma nova música." },
    { id: "listener.connected", label: "Ouvinte Conectado (listener.connected)", desc: "Disparado quando um ouvinte inicia uma sessão de streaming." },
    { id: "ad.played", label: "Comercial Veiculado (ad.played)", desc: "Disparado ao concluir a execução de um spot de publicidade." }
  ]

  useEffect(() => {
    loadDevConfig()
  }, [])

  const loadDevConfig = async () => {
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

        if (radioData.plan !== "STARTER") {
          // Fetch configs
          const config = await developerApi.getConfig()
          setApiKey(config.apiKey || "")
          setWebhookUrl(config.url || "")
          setWebhookActive(config.isActive || false)
          setSubscribedEvents(config.events || [])

          // Fetch logs
          const logsData = await developerApi.getLogs()
          setLogs(logsData)
        }
      }
    } catch (e) {
      toast({
        title: "Erro ao carregar",
        description: "Falha na conexão com as APIs de desenvolvedor.",
        variant: "destructive"
      })
    } finally {
      setLoading(false)
    }
  }

  const handleGenerateKey = async () => {
    if (!confirm("Gerar uma nova chave irá revogar a chave anterior de imediato. Deseja prosseguir?")) return
    setBtnLoading(true)
    try {
      const res = await developerApi.generateKey()
      setApiKey(res.apiKey)
      toast({
        title: "Nova Chave Gerada! 🔑",
        description: "A credencial anterior foi desabilitada."
      })
    } catch (err: any) {
      toast({
        title: "Falha ao gerar",
        description: err.message,
        variant: "destructive"
      })
    } finally {
      setBtnLoading(false)
    }
  }

  const handleCopyKey = () => {
    navigator.clipboard.writeText(apiKey)
    toast({
      title: "Chave Copiada!",
      description: "Copiado para a área de transferência."
    })
  }

  const handleEventToggle = (eventId: string) => {
    setSubscribedEvents(prev => 
      prev.includes(eventId) ? prev.filter(id => id !== eventId) : [...prev, eventId]
    )
  }

  const handleSaveWebhook = async (e: React.FormEvent) => {
    e.preventDefault()
    setBtnLoading(true)
    try {
      await developerApi.saveConfig({
        url: webhookUrl,
        events: subscribedEvents,
        isActive: webhookActive
      })
      toast({
        title: "Configurações Atualizadas! 🚀",
        description: "Os webhooks foram salvos e ativados conforme as regras."
      })
      loadDevConfig()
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
      <DashboardHeader heading="Portal do Desenvolvedor" text="Integre a programação da rádio com servidores e apps externos usando webhooks e chaves de API.">
        <div className="flex gap-2">
          {radio && (
            <Badge className={isStarter ? "bg-yellow-500/10 text-yellow-400 border-yellow-500/20" : "bg-green-500/10 text-green-400 border-green-500/20"}>
              {isStarter ? "Upgrade Requerido" : "API Habilitada"}
            </Badge>
          )}
        </div>
      </DashboardHeader>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 relative">
        {isStarter && (
          <div className="absolute inset-0 bg-black/85 backdrop-blur-[2px] z-20 flex flex-col items-center justify-center p-6 text-center rounded-xl">
            <Key className="h-10 w-10 text-primary mb-2" />
            <h4 className="font-extrabold text-sm text-neutral-100">Portal do Desenvolvedor Bloqueado</h4>
            <p className="text-xs text-neutral-400 max-w-sm mt-1 mb-4">Acesso às chaves de API de streaming e integrações por webhooks automáticos estão disponíveis apenas nos planos **Pro** e **Enterprise**.</p>
            <Button size="sm" onClick={() => window.location.href = '/settings/billing'}>Fazer Upgrade do Plano</Button>
          </div>
        )}

        {/* Left Column: API key and Webhook form */}
        <div className="lg:col-span-2 space-y-4">
          
          {/* API Key Card */}
          <Card>
            <CardHeader className="pb-3 border-b">
              <CardTitle className="text-sm font-semibold flex items-center gap-1.5 text-foreground">
                <Key className="h-4 w-4 text-primary" />
                Chave de API Pública
              </CardTitle>
              <CardDescription className="text-[11px]">Credencial secreta de autenticação para scripts externos</CardDescription>
            </CardHeader>
            <CardContent className="pt-4 space-y-4">
              <div className="flex gap-2 text-xs">
                <div className="relative flex-1">
                  <Input 
                    type={showKey ? "text" : "password"}
                    value={apiKey}
                    readOnly
                    className="pr-10 font-mono text-[11px] h-10"
                  />
                  <Button
                    type="button" variant="ghost" size="icon"
                    onClick={() => setShowKey(!showKey)}
                    className="absolute right-1.5 top-1 h-8 w-8 text-muted-foreground hover:text-foreground"
                  >
                    {showKey ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </Button>
                </div>
                <Button variant="outline" size="icon" className="h-10 w-10" onClick={handleCopyKey} disabled={!apiKey}>
                  <Copy className="h-4 w-4" />
                </Button>
                <Button variant="outline" size="icon" className="h-10 w-10 text-amber-500" onClick={handleGenerateKey} disabled={btnLoading}>
                  <RefreshCw className="h-4 w-4" />
                </Button>
              </div>
            </CardContent>
          </Card>

          {/* Webhook configuration Card */}
          <Card>
            <CardHeader className="pb-3 border-b">
              <CardTitle className="text-sm font-semibold flex items-center gap-1.5 text-foreground">
                <Globe className="h-4 w-4 text-primary" />
                Configurar Endpoints de Webhook
              </CardTitle>
              <CardDescription className="text-[11px]">Receba notificações JSON em tempo real em sua aplicação</CardDescription>
            </CardHeader>
            <CardContent className="pt-4">
              <form onSubmit={handleSaveWebhook} className="space-y-4 text-xs">
                <div className="flex items-center justify-between">
                  <div className="space-y-0.5">
                    <span className="font-bold text-foreground">Status do Webhook</span>
                    <p className="text-[10px] text-muted-foreground">Habilite ou suspenda o envio automático de eventos.</p>
                  </div>
                  <input 
                    type="checkbox" 
                    checked={webhookActive}
                    onChange={(e) => setWebhookActive(e.target.checked)}
                    className="rounded border-input text-primary h-4.5 w-4.5 cursor-pointer"
                  />
                </div>

                <div className="space-y-1.5">
                  <label className="text-[10px] text-muted-foreground uppercase font-bold">URL de Destino</label>
                  <Input 
                    placeholder="https://api.seudominio.com/webhooks/radio"
                    value={webhookUrl}
                    onChange={(e) => setWebhookUrl(e.target.value)}
                    className="h-10"
                  />
                </div>

                <div className="space-y-2">
                  <span className="text-[10px] text-muted-foreground uppercase font-bold">Eventos Assinados</span>
                  <div className="space-y-2 mt-1">
                    {availableEvents.map(evt => (
                      <div key={evt.id} className="flex items-start gap-2.5 p-2 bg-muted/30 rounded border">
                        <input 
                          type="checkbox" 
                          id={evt.id}
                          checked={subscribedEvents.includes(evt.id)}
                          onChange={() => handleEventToggle(evt.id)}
                          className="rounded border-input text-primary h-4 w-4 mt-0.5 cursor-pointer"
                        />
                        <label htmlFor={evt.id} className="cursor-pointer">
                          <div className="font-semibold text-foreground">{evt.label}</div>
                          <div className="text-[10px] text-muted-foreground mt-0.5">{evt.desc}</div>
                        </label>
                      </div>
                    ))}
                  </div>
                </div>

                <Button type="submit" className="w-full h-9 font-semibold text-xs gap-1.5" disabled={btnLoading}>
                  {btnLoading ? (
                    <>
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      Salvando configurações...
                    </>
                  ) : (
                    <>
                      <Save className="h-4 w-4" />
                      Salvar Integração de Webhook
                    </>
                  )}
                </Button>
              </form>
            </CardContent>
          </Card>
        </div>

        {/* Right Column: Webhook Logs list */}
        <div className="lg:col-span-1 space-y-4">
          <Card>
            <CardHeader className="pb-3 border-b">
              <CardTitle className="text-sm font-semibold flex items-center gap-1.5 text-foreground">
                <Activity className="h-4 w-4 text-primary" />
                Logs de Envio Recentes
              </CardTitle>
            </CardHeader>
            <CardContent className="p-0">
              <ScrollArea className="h-[430px]">
                {loading ? (
                  <div className="p-4 text-center text-xs text-muted-foreground">Carregando logs...</div>
                ) : logs.length === 0 ? (
                  <div className="p-6 text-center text-xs text-muted-foreground flex flex-col items-center justify-center">
                    <Activity className="h-6 w-6 mb-1.5 text-muted-foreground/60" />
                    Nenhum disparo registrado ainda.
                  </div>
                ) : (
                  logs.map((log) => {
                    const isSuccess = log.statusCode >= 200 && log.statusCode < 300
                    return (
                      <div 
                        key={log.id} 
                        onClick={() => setSelectedLog(log)}
                        className="p-3 border-b hover:bg-muted/50 cursor-pointer flex justify-between items-center transition-colors text-xs"
                      >
                        <div>
                          <div className="font-semibold text-foreground">{log.event}</div>
                          <div className="text-[10px] text-muted-foreground font-mono" suppressHydrationWarning>{new Date(log.timestamp).toLocaleTimeString()}</div>
                        </div>
                        <Badge className={isSuccess ? "bg-green-500/10 text-green-600 dark:text-green-400 border-green-500/20" : "bg-red-500/10 text-red-600 dark:text-red-400 border-red-500/20"}>
                          {log.statusCode}
                        </Badge>
                      </div>
                    )
                  })
                )}
              </ScrollArea>
            </CardContent>
          </Card>
        </div>

      </div>

      {/* Log Details Modal */}
      {selectedLog && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <Card className="w-full max-w-xl">
            <CardHeader>
              <CardTitle className="text-sm font-bold flex items-center gap-1.5">
                <FileCode className="h-4 w-4 text-primary" />
                Detalhes do Payload do Webhook
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3.5 text-xs">
              <div className="grid grid-cols-2 gap-2 text-[10px] text-neutral-400 bg-neutral-950 p-2.5 rounded border border-neutral-800/80 font-mono">
                <div>URL: {selectedLog.url}</div>
                <div>Status: {selectedLog.statusCode}</div>
                <div suppressHydrationWarning>Timestamp: {new Date(selectedLog.timestamp).toLocaleString()}</div>
                <div>Evento: {selectedLog.event}</div>
              </div>

              <div className="space-y-1">
                <span className="font-semibold text-neutral-300">Payload Enviado (JSON):</span>
                <pre className="p-2.5 bg-neutral-950 border border-neutral-800 rounded text-[9px] font-mono text-green-400 overflow-x-auto max-h-40">
                  {JSON.stringify(selectedLog.payload, null, 2)}
                </pre>
              </div>

              <div className="space-y-1">
                <span className="font-semibold text-neutral-300">Resposta do Servidor:</span>
                <pre className="p-2.5 bg-neutral-950 border border-neutral-800 rounded text-[9px] font-mono text-neutral-300 overflow-x-auto max-h-24">
                  {selectedLog.response || "Sem resposta"}
                </pre>
              </div>

              <div className="flex justify-end pt-2">
                <Button size="sm" onClick={() => setSelectedLog(null)}>Fechar</Button>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </DashboardShell>
  )
}
