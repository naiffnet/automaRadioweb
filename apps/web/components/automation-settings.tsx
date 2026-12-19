"use client"

import { useEffect, useState, useRef } from "react"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Switch } from "@/components/ui/switch"
import { Label } from "@/components/ui/label"
import { Input } from "@/components/ui/input"
import { Separator } from "@/components/ui/separator"
import { Play, Square, RefreshCw, Terminal, Cpu, Info, Loader2 } from "lucide-react"
import { automationApi } from "@/lib/api"
import { useToast } from "@/hooks/use-toast"
import { useAuth } from "@/hooks/use-auth"

export function AutomationSettings() {
  const { toast } = useToast()
  const { isAuthenticated } = useAuth()
  const [status, setStatus] = useState<"running" | "stopped" | "failed">("stopped")
  const [isSimulated, setIsSimulated] = useState(false)
  const [pid, setPid] = useState<number | undefined>(undefined)
  const [logs, setLogs] = useState<string[]>([])
  const [isLoading, setIsLoading] = useState(false)
  const [isPolling, setIsPolling] = useState(true)

  // Settings states
  const [crossfade, setCrossfade] = useState("2.0")
  const [silenceThreshold, setSilenceThreshold] = useState("5.0")
  const [autoStart, setAutoStart] = useState(true)

  const logConsoleRef = useRef<HTMLDivElement>(null)

  // Fetch status helper
  const fetchStatus = async (showLoading = false) => {
    if (!isAuthenticated) return
    if (showLoading) setIsLoading(true)
    try {
      const res = await automationApi.getStatus()
      if (res) {
        setStatus(res.status || "stopped")
        setIsSimulated(res.isSimulated || false)
        setPid(res.pid)
        setLogs(res.logs || [])
      }
    } catch (err: any) {
      // Gracefully catch auth or network error without throwing to Next.js dev overlay
    } finally {
      if (showLoading) setIsLoading(false)
    }
  }

  // Poll status when active and authenticated
  useEffect(() => {
    if (!isAuthenticated) return

    fetchStatus(true)
    
    let timer: NodeJS.Timeout
    if (isPolling) {
      timer = setInterval(() => {
        fetchStatus(false)
      }, 5000)
    }

    return () => {
      if (timer) clearInterval(timer)
    }
  }, [isPolling, isAuthenticated])

  // Scroll logs to bottom
  useEffect(() => {
    if (logConsoleRef.current) {
      logConsoleRef.current.scrollTop = logConsoleRef.current.scrollHeight
    }
  }, [logs])

  const handleStart = async () => {
    setIsLoading(true)
    try {
      const res = await automationApi.start()
      if (res.success) {
        setStatus(res.status as any)
        setIsSimulated(res.isSimulated)
        setPid(res.pid)
        toast({
          title: "Motor Iniciado",
          description: `O motor de transmissão foi iniciado em modo ${res.isSimulated ? "Simulado" : "Real"}.`,
        })
        fetchStatus()
      }
    } catch (err: any) {
      toast({
        title: "Erro ao iniciar motor",
        description: err.message || "Ocorreu um erro no servidor.",
        variant: "destructive",
      })
    } finally {
      setIsLoading(false)
    }
  }

  const handleStop = async () => {
    setIsLoading(true)
    try {
      const res = await automationApi.stop()
      if (res.success) {
        setStatus(res.status as any)
        setPid(undefined)
        toast({
          title: "Motor Parado",
          description: "O motor de transmissão foi desligado com sucesso.",
        })
        fetchStatus()
      }
    } catch (err: any) {
      toast({
        title: "Erro ao parar motor",
        description: err.message || "Ocorreu um erro no servidor.",
        variant: "destructive",
      })
    } finally {
      setIsLoading(false)
    }
  }

  const handleReload = async () => {
    setIsLoading(true)
    try {
      const res = await automationApi.reload()
      if (res.success) {
        setStatus(res.status as any)
        setIsSimulated(res.isSimulated)
        setPid(res.pid)
        toast({
          title: "Motor Reiniciado",
          description: "O script de transmissão foi recompilado e o motor reiniciado.",
        })
        fetchStatus()
      }
    } catch (err: any) {
      toast({
        title: "Erro ao reiniciar",
        description: err.message || "Ocorreu um erro no servidor.",
        variant: "destructive",
      })
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Status card */}
        <Card className="md:col-span-1">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Cpu className="h-5 w-5 text-primary" />
              Status do Motor
            </CardTitle>
            <CardDescription>Painel operacional da automação Liquidsoap</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium">Status do Processo:</span>
              <div className="flex items-center gap-2">
                <span
                  className={`inline-block h-3.5 w-3.5 rounded-full ${
                    status === "running"
                      ? "bg-green-500 animate-pulse"
                      : status === "failed"
                      ? "bg-red-500"
                      : "bg-zinc-400"
                  }`}
                />
                <span className="font-semibold uppercase text-sm">
                  {status === "running" ? "Online" : status === "failed" ? "Falha" : "Offline"}
                </span>
              </div>
            </div>

            {status === "running" && (
              <>
                <div className="flex items-center justify-between text-xs text-muted-foreground">
                  <span>Modo de Operação:</span>
                  <span className="font-medium text-foreground">
                    {isSimulated ? "Simulado (Ambiente Dev)" : "Real (Liquidsoap Core)"}
                  </span>
                </div>
                {pid && (
                  <div className="flex items-center justify-between text-xs text-muted-foreground">
                    <span>Process PID:</span>
                    <span className="font-mono font-medium text-foreground">{pid}</span>
                  </div>
                )}
              </>
            )}

            <Separator />

            <div className="flex flex-col gap-2">
              {status !== "running" ? (
                <Button onClick={handleStart} disabled={isLoading} className="w-full">
                  {isLoading ? (
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  ) : (
                    <Play className="mr-2 h-4 w-4" />
                  )}
                  Iniciar Automação
                </Button>
              ) : (
                <Button onClick={handleStop} disabled={isLoading} variant="destructive" className="w-full">
                  {isLoading ? (
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  ) : (
                    <Square className="mr-2 h-4 w-4" />
                  )}
                  Parar Automação
                </Button>
              )}

              <Button
                onClick={handleReload}
                disabled={isLoading || status !== "running"}
                variant="outline"
                className="w-full"
              >
                {isLoading ? (
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                ) : (
                  <RefreshCw className="mr-2 h-4 w-4" />
                )}
                Compilar & Recarregar
              </Button>
            </div>
          </CardContent>
          <CardFooter className="bg-muted/50 py-3 flex gap-2">
            <Info className="h-4 w-4 text-muted-foreground shrink-0 mt-0.5" />
            <span className="text-[11px] text-muted-foreground leading-snug">
              Em desenvolvimento, se o Liquidsoap não estiver instalado localmente, o servidor simula a execução gerando logs e atualizando a audiência.
            </span>
          </CardFooter>
        </Card>

        {/* Configuration Card */}
        <Card className="md:col-span-2">
          <CardHeader>
            <CardTitle>Configurações de Fluxo</CardTitle>
            <CardDescription>Parâmetros do gerador de script Liquidsoap</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="crossfade">Crossfade (segundos)</Label>
                <Input
                  id="crossfade"
                  type="number"
                  step="0.1"
                  value={crossfade}
                  onChange={(e) => setCrossfade(e.target.value)}
                />
                <span className="text-[10px] text-muted-foreground">Tempo de transição suave entre faixas</span>
              </div>
              <div className="space-y-2">
                <Label htmlFor="silence">Detector de Silêncio (segundos)</Label>
                <Input
                  id="silence"
                  type="number"
                  step="0.5"
                  value={silenceThreshold}
                  onChange={(e) => setSilenceThreshold(e.target.value)}
                />
                <span className="text-[10px] text-muted-foreground">Tempo máximo de silêncio antes do fallback</span>
              </div>
            </div>

            <Separator />

            <div className="flex items-center justify-between">
              <div className="space-y-0.5">
                <Label htmlFor="auto-start">Autostart no Setup</Label>
                <p className="text-xs text-muted-foreground">Inicia o Liquidsoap automaticamente com o servidor</p>
              </div>
              <Switch id="auto-start" checked={autoStart} onCheckedChange={setAutoStart} />
            </div>

            <div className="flex items-center justify-between">
              <div className="space-y-0.5">
                <Label htmlFor="logs-poll">Monitoramento em Tempo Real</Label>
                <p className="text-xs text-muted-foreground">Atualiza os logs operacionais a cada 3s</p>
              </div>
              <Switch id="logs-poll" checked={isPolling} onCheckedChange={setIsPolling} />
            </div>
          </CardContent>
          <CardFooter>
            <Button variant="secondary" className="ml-auto">
              Salvar Parâmetros
            </Button>
          </CardFooter>
        </Card>
      </div>

      {/* Terminal logs block */}
      <Card>
        <CardHeader className="py-3 bg-zinc-950 border-b border-zinc-800 rounded-t-lg">
          <CardTitle className="text-sm font-mono text-zinc-100 flex items-center gap-2">
            <Terminal className="h-4 w-4 text-green-400" />
            console.log — Liquidsoap Runtime Output
          </CardTitle>
        </CardHeader>
        <CardContent className="p-0 bg-zinc-950 text-zinc-200 font-mono text-xs rounded-b-lg">
          <div
            ref={logConsoleRef}
            className="h-[300px] overflow-y-auto p-4 space-y-1.5 selection:bg-zinc-800 selection:text-green-300"
          >
            {logs.length === 0 ? (
              <span className="text-zinc-500 italic">Nenhum log recebido do motor.</span>
            ) : (
              logs.map((log, index) => {
                let colorClass = "text-zinc-300"
                if (log.includes("[ERROR]") || log.includes("failed")) colorClass = "text-red-400 font-semibold"
                if (log.includes("[SYSTEM]")) colorClass = "text-cyan-400 font-semibold"
                if (log.includes("Now playing")) colorClass = "text-green-400"
                if (log.includes("publicitary spot")) colorClass = "text-yellow-400"
                return (
                  <div key={index} className={`${colorClass} whitespace-pre-wrap leading-relaxed border-l-2 border-zinc-800 pl-2`}>
                    {log}
                  </div>
                )
              })
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
