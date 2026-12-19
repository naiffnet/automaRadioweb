'use client'

import React, { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import Link from 'next/link'
import { DashboardHeader } from '@/components/dashboard/dashboard-header'
import { DashboardShell } from '@/components/dashboard/dashboard-shell'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs'
import { Badge } from '@/components/ui/badge'
import {
  Mic,
  Radio,
  Users,
  BarChart2,
  Calendar,
  Clock,
  Music,
  Play,
  Settings,
  AlertCircle,
  Loader2,
} from 'lucide-react'
import { useAuth } from '@/hooks/use-auth'
import { analyticsApi, programsApi } from '@/lib/api'
import { PWAInstallPrompt } from '@/components/pwa-install-prompt'
import { OfflineIndicator } from '@/components/offline-indicator'

export default function DashboardPage() {
  const { isAuthenticated, isLoading: authLoading, activeRadio } = useAuth()
  const router = useRouter()

  const [stats, setStats] = useState({
    currentListeners: 0,
    listenersToday: 0,
    totalTracks: 0,
    tracksAddedThisWeek: 0,
    activeAdSpots: 0,
    programsToday: 0,
  })
  const [todayPrograms, setTodayPrograms] = useState<any[]>([])
  const [statsLoading, setStatsLoading] = useState(true)

  // Fetch real analytics overview and programs
  useEffect(() => {
    async function loadDashboardData() {
      setStatsLoading(true)
      try {
        if (!isAuthenticated || !activeRadio) {
          // Default mock data when offline or not logged in
          setStats({
            currentListeners: 42,
            listenersToday: 380,
            totalTracks: 1250,
            tracksAddedThisWeek: 18,
            activeAdSpots: 8,
            programsToday: 4,
          })
          setTodayPrograms([
            { id: "1", title: "Manhã Sertaneja", host: "Zé da Viola", schedules: [{ startTime: "08:00", durationMin: 120 }] },
            { id: "2", title: "As Melhores do Pop", host: "DJ Marcos", schedules: [{ startTime: "14:00", durationMin: 90 }] },
            { id: "3", title: "Conexão Noturna", host: "Ana Clara", schedules: [{ startTime: "20:00", durationMin: 60 }] },
          ])
          return
        }

        const [overviewData, agendaData] = await Promise.all([
          analyticsApi.overview().catch(() => ({} as any)),
          programsApi.todayAgenda().catch(() => ({ data: [] } as any)),
        ])

        setStats({
          currentListeners: overviewData?.currentListeners || 0,
          listenersToday: overviewData?.listenersToday || 0,
          totalTracks: overviewData?.totalTracks || 0,
          tracksAddedThisWeek: overviewData?.tracksAddedThisWeek || 0,
          activeAdSpots: overviewData?.activeAdSpots || 0,
          programsToday: overviewData?.programsToday || 0,
        })

        setTodayPrograms(Array.isArray(agendaData?.data) ? agendaData.data : [])
      } catch (err) {
        console.error('Error loading dashboard stats:', err)
      } finally {
        setStatsLoading(false)
      }
    }

    loadDashboardData()
  }, [isAuthenticated, activeRadio])

  return (
    <DashboardShell>
      <DashboardHeader
        heading="Dashboard"
        text={`Bem-vindo ao painel de controle da ${activeRadio?.name || 'sua rádio'}.`}
      >
        <div className="flex space-x-2">
          <Button asChild>
            <Link href="/studio/live">
              <Mic className="mr-2 h-4 w-4" />
              Iniciar Transmissão
            </Link>
          </Button>
        </div>
      </DashboardHeader>

      {/* KPI Cards */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Ouvintes Atuais</CardTitle>
            <Users className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            {statsLoading ? (
              <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
            ) : (
              <div className="text-2xl font-bold">{stats.currentListeners}</div>
            )}
            <p className="text-xs text-muted-foreground">
              {stats.currentListeners > 0
                ? 'Transmissão ativa'
                : 'Nenhuma transmissão ativa'}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Ouvintes Hoje</CardTitle>
            <Radio className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            {statsLoading ? (
              <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
            ) : (
              <div className="text-2xl font-bold">{stats.listenersToday}</div>
            )}
            <p className="text-xs text-muted-foreground">
              Sessões de escuta registradas hoje
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Músicas na Biblioteca</CardTitle>
            <Music className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            {statsLoading ? (
              <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
            ) : (
              <div className="text-2xl font-bold">{stats.totalTracks}</div>
            )}
            <p className="text-xs text-muted-foreground">
              +{stats.tracksAddedThisWeek} adicionadas esta semana
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Campanhas Ativas</CardTitle>
            <BarChart2 className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            {statsLoading ? (
              <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
            ) : (
              <div className="text-2xl font-bold">{stats.activeAdSpots}</div>
            )}
            <p className="text-xs text-muted-foreground">
              Spots publicitários agendados
            </p>
          </CardContent>
        </Card>
      </div>

      <Tabs defaultValue="overview" className="space-y-4 mt-4">
        <TabsList>
          <TabsTrigger value="overview">Visão Geral</TabsTrigger>
          <TabsTrigger value="schedule">Agenda</TabsTrigger>
          <TabsTrigger value="analytics">Análises</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-4">
          <div className="grid gap-4 md:grid-cols-2">
            {/* Today's Programs Schedule */}
            <Card>
              <CardHeader>
                <CardTitle>Próximos Programas</CardTitle>
                <CardDescription>Grade agendada para o dia de hoje</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                {statsLoading ? (
                  <div className="flex items-center justify-center py-6">
                    <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
                  </div>
                ) : todayPrograms.length === 0 ? (
                  <div className="text-center py-6 text-muted-foreground text-sm">
                    <AlertCircle className="h-8 w-8 mx-auto mb-2 text-muted-foreground/60" />
                    Sem programas agendados para hoje.
                  </div>
                ) : (
                  todayPrograms.map((program, index) => (
                    <div
                      key={program.id || index}
                      className="flex items-center justify-between border-b pb-2 last:border-0 last:pb-0"
                    >
                      <div className="flex items-center space-x-3">
                        <Badge variant="outline" className="flex items-center">
                          <Clock className="mr-1 h-3 w-3" />
                          {program.schedules?.[0]?.startTime || '00:00'}
                        </Badge>
                        <div>
                          <div className="font-medium text-sm">{program.title}</div>
                          <div className="text-xs text-muted-foreground">{program.host}</div>
                        </div>
                      </div>
                      <Badge variant="secondary">
                        {program.schedules?.[0]?.durationMin || 60}m
                      </Badge>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>

            {/* Simulated activity log with real context */}
            <Card>
              <CardHeader>
                <CardTitle>Histórico Recente</CardTitle>
                <CardDescription>Atividades recentes registradas</CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                {[
                  {
                    time: 'Hoje, 10:15',
                    action: 'Transmissão encerrada',
                    details: 'Duração: 2h 15min',
                    icon: Radio,
                  },
                  {
                    time: 'Hoje, 09:30',
                    action: 'Música adicionada',
                    details: ' Flowers - Miley Cyrus',
                    icon: Music,
                  },
                  {
                    time: 'Ontem, 18:00',
                    action: 'Nova campanha',
                    details: 'Anunciante Bom Preço ativo',
                    icon: Calendar,
                  },
                ].map((activity, index) => (
                  <div
                    key={index}
                    className="flex items-start space-x-3 border-b pb-2 last:border-0 last:pb-0 text-sm"
                  >
                    <div className="mt-0.5">
                      <activity.icon className="h-4 w-4 text-muted-foreground" />
                    </div>
                    <div>
                      <div className="font-medium">{activity.action}</div>
                      <div className="text-xs text-muted-foreground">{activity.details}</div>
                      <div className="text-[10px] text-muted-foreground/60">{activity.time}</div>
                    </div>
                  </div>
                ))}
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="schedule" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Grade Semanal</CardTitle>
              <CardDescription>Visão geral da grade completa</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="text-center py-10">
                <Calendar className="h-10 w-10 mx-auto text-muted-foreground mb-2" />
                <h3 className="text-base font-medium">Grade da programação</h3>
                <p className="text-xs text-muted-foreground mb-4">
                  Acesse o menu de agenda para ver e agendar novos programas
                </p>
                <Button asChild size="sm">
                  <Link href="/schedule/agenda">Ver Agenda Completa</Link>
                </Button>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="analytics" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Gráficos de Audiência</CardTitle>
              <CardDescription>Histórico e picos de audiência</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="text-center py-10">
                <BarChart2 className="h-10 w-10 mx-auto text-muted-foreground mb-2" />
                <h3 className="text-base font-medium">Relatórios detalhados</h3>
                <p className="text-xs text-muted-foreground mb-4">
                  Acesse análises completas para ver a evolução de ouvintes
                </p>
                <Button asChild size="sm">
                  <Link href="/analytics/audience">Ver Análises Completas</Link>
                </Button>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      <PWAInstallPrompt />
      <OfflineIndicator />
    </DashboardShell>
  )
}
