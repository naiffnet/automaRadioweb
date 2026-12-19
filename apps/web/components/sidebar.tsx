"use client"

import Link from "next/link"
import { usePathname } from "next/navigation"
import { Button } from "@/components/ui/button"
import { ScrollArea } from "@/components/ui/scroll-area"
import { ThemeSwitcher } from "@/components/theme-switcher"
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuItem,
  SidebarMenuButton,
  SidebarMenuSub,
  SidebarMenuSubButton,
  SidebarMenuSubItem,
} from "@/components/ui/sidebar"
import {
  Radio,
  LayoutDashboard,
  Calendar,
  BarChart2,
  Settings,
  Users,
  MessageSquare,
  Mic,
  Library,
  Clock,
  Bell,
  HelpCircle,
  LogOut,
  Database,
} from "lucide-react"

import { useState } from "react"
import { useAuth } from "@/hooks/use-auth"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"

export function AppSidebar() {
  const pathname = usePathname()
  const { logout } = useAuth()
  const [helpOpen, setHelpOpen] = useState(false)

  return (
    <>
      <Sidebar className="sidebar colorful:border-r-0">
        <SidebarHeader className="border-b colorful:border-sidebar-accent/30">
          <div className="flex items-center space-x-2 px-4 py-2">
            <Radio className="h-6 w-6 text-primary colorful:text-accent" />
            <span className="font-bold text-xl colorful:bg-gradient-to-r colorful:from-primary colorful:to-accent colorful:bg-clip-text colorful:text-transparent">
              RadioHub
            </span>
          </div>
        </SidebarHeader>
        <SidebarContent>
          <ScrollArea className="h-[calc(100vh-8rem)]">
            <SidebarMenu>
              <SidebarMenuItem>
                <SidebarMenuButton asChild isActive={pathname === "/"} className="active:scale-[0.98] transition-transform">
                  <Link href="/">
                    <LayoutDashboard className="h-4 w-4" />
                    <span>Dashboard</span>
                  </Link>
                </SidebarMenuButton>
              </SidebarMenuItem>

              <SidebarMenuItem>
                <SidebarMenuButton asChild isActive={pathname === "/studio/live" || pathname === "/studio"} className="active:scale-[0.98] transition-transform">
                  <Link href="/studio/live">
                    <Mic className="h-4 w-4" />
                    <span>Estúdio ao Vivo</span>
                  </Link>
                </SidebarMenuButton>
              </SidebarMenuItem>

              <SidebarMenuItem>
                <SidebarMenuButton asChild isActive={pathname.startsWith("/schedule")} className="active:scale-[0.98] transition-transform">
                  <Link href="/schedule/agenda">
                    <Calendar className="h-4 w-4" />
                    <span>Agenda</span>
                  </Link>
                </SidebarMenuButton>
                <SidebarMenuSub>
                  <SidebarMenuSubItem>
                    <SidebarMenuSubButton asChild isActive={pathname === "/schedule/agenda"} className="active:scale-[0.98] transition-transform">
                      <Link href="/schedule/agenda">Programação</Link>
                    </SidebarMenuSubButton>
                  </SidebarMenuSubItem>
                  <SidebarMenuSubItem>
                    <SidebarMenuSubButton asChild isActive={pathname === "/schedule/advertising"} className="active:scale-[0.98] transition-transform">
                      <Link href="/schedule/advertising">Inserções Publicitárias</Link>
                    </SidebarMenuSubButton>
                  </SidebarMenuSubItem>
                  <SidebarMenuSubItem>
                    <SidebarMenuSubButton asChild isActive={pathname === "/schedule/calendar"} className="active:scale-[0.98] transition-transform">
                      <Link href="/schedule/calendar">Calendário</Link>
                    </SidebarMenuSubButton>
                  </SidebarMenuSubItem>
                </SidebarMenuSub>
              </SidebarMenuItem>

              <SidebarMenuItem>
                <SidebarMenuButton asChild isActive={pathname.startsWith("/library")} className="active:scale-[0.98] transition-transform">
                  <Link href="/library/music">
                    <Library className="h-4 w-4" />
                    <span>Biblioteca</span>
                  </Link>
                </SidebarMenuButton>
                <SidebarMenuSub>
                  <SidebarMenuSubItem>
                    <SidebarMenuSubButton asChild isActive={pathname === "/library/music"} className="active:scale-[0.98] transition-transform">
                      <Link href="/library/music">Músicas</Link>
                    </SidebarMenuSubButton>
                  </SidebarMenuSubItem>
                  <SidebarMenuSubItem>
                    <SidebarMenuSubButton asChild isActive={pathname === "/library/playlists"} className="active:scale-[0.98] transition-transform">
                      <Link href="/library/playlists">Playlists</Link>
                    </SidebarMenuSubButton>
                  </SidebarMenuSubItem>
                  <SidebarMenuSubItem>
                    <SidebarMenuSubButton asChild isActive={pathname === "/library/effects"} className="active:scale-[0.98] transition-transform">
                      <Link href="/library/effects">Efeitos Sonoros</Link>
                    </SidebarMenuSubButton>
                  </SidebarMenuSubItem>
                </SidebarMenuSub>
              </SidebarMenuItem>

              <SidebarMenuItem>
                <SidebarMenuButton asChild isActive={pathname.startsWith("/analytics")} className="active:scale-[0.98] transition-transform">
                  <Link href="/analytics/audience">
                    <BarChart2 className="h-4 w-4" />
                    <span>Análises</span>
                  </Link>
                </SidebarMenuButton>
                <SidebarMenuSub>
                  <SidebarMenuSubItem>
                    <SidebarMenuSubButton asChild isActive={pathname === "/analytics/audience"} className="active:scale-[0.98] transition-transform">
                      <Link href="/analytics/audience">Audiência</Link>
                    </SidebarMenuSubButton>
                  </SidebarMenuSubItem>
                  <SidebarMenuSubItem>
                    <SidebarMenuSubButton asChild isActive={pathname === "/analytics/content"} className="active:scale-[0.98] transition-transform">
                      <Link href="/analytics/content">Conteúdo</Link>
                    </SidebarMenuSubButton>
                  </SidebarMenuSubItem>
                  <SidebarMenuSubItem>
                    <SidebarMenuSubButton asChild isActive={pathname === "/analytics/performance"} className="active:scale-[0.98] transition-transform">
                      <Link href="/analytics/performance">Desempenho</Link>
                    </SidebarMenuSubButton>
                  </SidebarMenuSubItem>
                </SidebarMenuSub>
              </SidebarMenuItem>

              <SidebarMenuItem>
                <SidebarMenuButton asChild isActive={pathname === "/audience"} className="active:scale-[0.98] transition-transform">
                  <Link href="/audience">
                    <Users className="h-4 w-4" />
                    <span>Ouvintes</span>
                  </Link>
                </SidebarMenuButton>
              </SidebarMenuItem>

              <SidebarMenuItem>
                <SidebarMenuButton asChild isActive={pathname === "/messages"} className="active:scale-[0.98] transition-transform">
                  <Link href="/messages">
                    <MessageSquare className="h-4 w-4" />
                    <span>Mensagens</span>
                  </Link>
                </SidebarMenuButton>
              </SidebarMenuItem>

              <SidebarMenuItem>
                <SidebarMenuButton asChild isActive={pathname === "/history"} className="active:scale-[0.98] transition-transform">
                  <Link href="/history">
                    <Clock className="h-4 w-4" />
                    <span>Histórico</span>
                  </Link>
                </SidebarMenuButton>
              </SidebarMenuItem>

              <SidebarMenuItem>
                <SidebarMenuButton asChild isActive={pathname === "/notifications"} className="active:scale-[0.98] transition-transform">
                  <Link href="/notifications">
                    <Bell className="h-4 w-4" />
                    <span>Notificações</span>
                  </Link>
                </SidebarMenuButton>
              </SidebarMenuItem>

              {/* Item para o Gerenciador Offline */}
              <SidebarMenuItem>
                <SidebarMenuButton asChild isActive={pathname === "/offline-manager"} className="active:scale-[0.98] transition-transform">
                  <Link href="/offline-manager">
                    <Database className="h-4 w-4" />
                    <span>Modo Offline</span>
                  </Link>
                </SidebarMenuButton>
              </SidebarMenuItem>

              <SidebarMenuItem>
                <SidebarMenuButton asChild isActive={pathname.startsWith("/settings")} className="active:scale-[0.98] transition-transform">
                  <Link href="/settings">
                    <Settings className="h-4 w-4" />
                    <span>Configurações</span>
                  </Link>
                </SidebarMenuButton>
                <SidebarMenuSub>
                  <SidebarMenuSubItem>
                    <SidebarMenuSubButton asChild isActive={pathname === "/settings"} className="active:scale-[0.98] transition-transform">
                      <Link href="/settings">Geral</Link>
                    </SidebarMenuSubButton>
                  </SidebarMenuSubItem>
                  <SidebarMenuSubItem>
                    <SidebarMenuSubButton asChild isActive={pathname === "/settings/billing"} className="active:scale-[0.98] transition-transform">
                      <Link href="/settings/billing">Faturamento SaaS</Link>
                    </SidebarMenuSubButton>
                  </SidebarMenuSubItem>
                  <SidebarMenuSubItem>
                    <SidebarMenuSubButton asChild isActive={pathname === "/settings/developer"} className="active:scale-[0.98] transition-transform">
                      <Link href="/settings/developer">Desenvolvedor & API</Link>
                    </SidebarMenuSubButton>
                  </SidebarMenuSubItem>
                  <SidebarMenuSubItem>
                    <SidebarMenuSubButton asChild isActive={pathname === "/settings/white-label"} className="active:scale-[0.98] transition-transform">
                      <Link href="/settings/white-label">White-Label</Link>
                    </SidebarMenuSubButton>
                  </SidebarMenuSubItem>
                </SidebarMenuSub>
              </SidebarMenuItem>
            </SidebarMenu>
          </ScrollArea>
        </SidebarContent>
        <SidebarFooter className="border-t border-sidebar-border p-3">
          <div className="flex flex-col space-y-2.5 pb-8 sm:pb-2">
            {/* Seletor Visual Claro / Escuro / Cores */}
            <div className="space-y-1">
              <span className="text-[10px] font-semibold text-sidebar-foreground/70 uppercase tracking-wider px-0.5">
                Tema de Visualização
              </span>
              <ThemeSwitcher variant="segmented" />
            </div>

            <Button
              variant="outline"
              size="sm"
              className="w-full justify-start h-9 bg-sidebar-accent/60 hover:bg-sidebar-accent border-sidebar-border text-sidebar-foreground hover:text-sidebar-foreground text-xs font-medium transition-colors shadow-sm"
              onClick={() => setHelpOpen(true)}
            >
              <HelpCircle className="mr-2 h-4 w-4 text-sky-400" />
              Ajuda e Suporte
            </Button>

            <Button
              variant="ghost"
              size="sm"
              className="w-full justify-start h-9 text-xs text-sidebar-foreground/80 hover:text-destructive hover:bg-destructive/10 transition-colors font-medium"
              onClick={() => logout()}
            >
              <LogOut className="mr-2 h-4 w-4" />
              Sair da Conta
            </Button>
          </div>
        </SidebarFooter>
      </Sidebar>

      {/* Modal de Ajuda e Suporte */}
      <Dialog open={helpOpen} onOpenChange={setHelpOpen}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2 text-base">
              <HelpCircle className="h-5 w-5 text-primary" />
              Central de Ajuda & Suporte RadioHub
            </DialogTitle>
            <DialogDescription className="text-xs text-neutral-400">
              Guia rápido de uso e atalhos para transmissão profissional.
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-3.5 text-xs">
            <div className="p-3 bg-neutral-950 rounded border border-neutral-800 space-y-2">
              <div className="font-semibold text-neutral-200">Atalhos do Estúdio ao Vivo</div>
              <div className="grid grid-cols-2 gap-1.5 text-neutral-400 font-mono text-[11px]">
                <div><span className="text-white font-bold bg-neutral-800 px-1.5 py-0.5 rounded">Espaço</span> : Play / Pause</div>
                <div><span className="text-white font-bold bg-neutral-800 px-1.5 py-0.5 rounded">M</span> : Microfone On/Off</div>
                <div><span className="text-white font-bold bg-neutral-800 px-1.5 py-0.5 rounded">F</span> : Mudo Geral</div>
                <div><span className="text-white font-bold bg-neutral-800 px-1.5 py-0.5 rounded">1 a 8</span> : Cartucheira</div>
              </div>
            </div>

            <div className="p-3 bg-neutral-950 rounded border border-neutral-800 space-y-1.5">
              <div className="font-semibold text-neutral-200">Status dos Serviços</div>
              <div className="flex items-center justify-between text-neutral-400">
                <span>Servidor Fastify API</span>
                <span className="text-emerald-400 font-bold">Online (Porta 3001)</span>
              </div>
              <div className="flex items-center justify-between text-neutral-400">
                <span>Engine de Playout Real-time</span>
                <span className="text-emerald-400 font-bold">Pronto</span>
              </div>
              <div className="flex items-center justify-between text-neutral-400">
                <span>Banco de Dados Local</span>
                <span className="text-emerald-400 font-bold">SQLite Conectado</span>
              </div>
            </div>

            <div className="p-3 bg-neutral-950 rounded border border-neutral-800 space-y-1">
              <div className="font-semibold text-neutral-200">Documentação Completa</div>
              <p className="text-neutral-400 text-[11px]">
                Acesse o arquivo <code className="text-primary font-mono">plano_unificacao_radiohub.md</code> na raiz do projeto para a arquitetura completa do ecossistema.
              </p>
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </>
  )
}

