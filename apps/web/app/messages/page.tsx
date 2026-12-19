'use client'

import React, { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import { DashboardHeader } from '@/components/dashboard/dashboard-header'
import { DashboardShell } from '@/components/dashboard/dashboard-shell'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Input } from '@/components/ui/input'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Avatar, AvatarFallback } from '@/components/ui/avatar'
import { Badge } from '@/components/ui/badge'
import { Textarea } from '@/components/ui/textarea'
import {
  Search,
  Filter,
  Star,
  Send,
  Trash2,
  Archive,
  Reply,
  Heart,
  ThumbsUp,
  Download,
  Radio,
  Loader2,
  AlertCircle,
  MessageSquare,
} from 'lucide-react'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { useAuth } from '@/hooks/use-auth'
import { messagesApi } from '@/lib/api'
import { useToast } from '@/hooks/use-toast'

export default function MessagesPage() {
  const { isAuthenticated, isLoading: authLoading } = useAuth()
  const router = useRouter()
  const { toast } = useToast()

  const [messages, setMessages] = useState<any[]>([])
  const [selectedMessage, setSelectedMessage] = useState<any | null>(null)
  const [loading, setLoading] = useState(true)
  const [searchQuery, setSearchQuery] = useState('')
  const [replyText, setReplyText] = useState('')

  // Redirect if not authenticated
  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      router.push('/login')
    }
  }, [isAuthenticated, authLoading, router])

  // Load messages from SQLite
  const loadMessages = async () => {
    setLoading(true)
    try {
      const res = await messagesApi.list()
      const list = Array.isArray(res?.data) ? res.data : []
      setMessages(list)
      if (list.length > 0) {
        setSelectedMessage(list[0])
      }
    } catch (err) {
      console.error('Error fetching messages:', err)
      setMessages([])
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (isAuthenticated) {
      loadMessages()
    } else if (!authLoading) {
      setLoading(false)
    }
  }, [isAuthenticated, authLoading])

  // Get sender initials for avatar
  const getInitials = (name: string) => {
    if (!name) return 'OU'
    const parts = name.split(' ')
    return parts.map((p) => p[0]).join('').substring(0, 2).toUpperCase()
  }

  // Mark message as read
  const handleSelectMessage = async (msg: any) => {
    setSelectedMessage(msg)
    if (!msg.isRead) {
      try {
        await messagesApi.markRead(msg.id)
        // Update local state
        setMessages((prev) =>
          prev.map((m) => (m.id === msg.id ? { ...m, isRead: true } : m))
        )
      } catch (err) {}
    }
  }

  // Predefined quick replies
  const quickReplies = [
    'Obrigado pela sua mensagem!',
    'Vamos tocar sua música em breve!',
    'Agradecemos seu feedback!',
    'Seu pedido de música foi anotado!',
  ]

  const handleQuickReplyChange = (val: string) => {
    if (val && val !== 'default') {
      const index = parseInt(val.split('-')[1])
      setReplyText(quickReplies[index])
    }
  }

  const handleSendReply = async () => {
    if (!replyText || !selectedMessage) return
    try {
      await messagesApi.reply(selectedMessage.id, replyText)
      toast({
        title: 'Resposta enviada!',
        description: `Sua resposta foi enviada ao ouvinte via WhatsApp.`,
      })
      setReplyText('')
      loadMessages() // Reload messages list to reflect changes
    } catch (err: any) {
      toast({
        title: 'Erro ao enviar resposta',
        description: err.message || 'Não foi possível enviar a mensagem.',
        variant: 'destructive',
      })
    }
  }

  if (authLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    )
  }

  const unreadCount = messages.filter((m) => !m.isRead).length

  return (
    <DashboardShell>
      <DashboardHeader heading="Mensagens" text="Gerencie a interação dos seus ouvintes em tempo real.">
        <Button variant="outline" onClick={loadMessages}>
          Atualizar Caixa
        </Button>
      </DashboardHeader>

      <Tabs defaultValue="inbox" className="space-y-4">
        <TabsList>
          <TabsTrigger value="inbox">Caixa de Entrada</TabsTrigger>
        </TabsList>

        <div className="grid grid-cols-1 md:grid-cols-[350px_1fr] gap-4">
          {/* Left Panel: Messages list */}
          <Card className="md:h-[calc(100vh-220px)]">
            <CardHeader className="p-4">
              <div className="flex items-center justify-between">
                <CardTitle className="text-base font-semibold">Inbox</CardTitle>
                <Badge variant={unreadCount > 0 ? 'default' : 'secondary'}>
                  {unreadCount} não lidas
                </Badge>
              </div>
              <div className="flex items-center space-x-2 mt-2">
                <div className="relative flex-1">
                  <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
                  <Input
                    type="search"
                    placeholder="Filtrar por nome..."
                    className="pl-8 h-9"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                  />
                </div>
              </div>
            </CardHeader>
            <CardContent className="p-0">
              <ScrollArea className="h-[calc(100vh-320px)]">
                {loading ? (
                  <div className="flex items-center justify-center py-10">
                    <Loader2 className="h-6 w-6 animate-spin text-primary" />
                  </div>
                ) : messages.length === 0 ? (
                  <div className="text-center py-10 text-muted-foreground text-xs">
                    Sem mensagens recebidas.
                  </div>
                ) : (
                  messages
                    .filter((m) =>
                      m.fromName?.toLowerCase().includes(searchQuery.toLowerCase())
                    )
                    .map((message) => (
                      <div
                        key={message.id}
                        onClick={() => handleSelectMessage(message)}
                        className={`p-3 border-b hover:bg-muted/50 cursor-pointer transition-colors ${
                          selectedMessage?.id === message.id ? 'bg-muted' : ''
                        } ${!message.isRead ? 'border-l-4 border-l-primary bg-primary/5' : ''}`}
                      >
                        <div className="flex items-start space-x-3">
                          <Avatar className="h-8 w-8">
                            <AvatarFallback className="text-xs">
                              {getInitials(message.fromName || 'Ouvinte')}
                            </AvatarFallback>
                          </Avatar>
                          <div className="flex-1 min-w-0">
                            <div className="flex justify-between items-start">
                              <div className="font-semibold text-xs truncate">
                                {message.fromName || 'Ouvinte Anônimo'}
                              </div>
                              <span className="text-[10px] text-muted-foreground" suppressHydrationWarning>
                                {new Date(message.createdAt).toLocaleTimeString('pt-BR', {
                                  hour: '2-digit',
                                  minute: '2-digit',
                                })}
                              </span>
                            </div>
                            <div className="text-xs text-muted-foreground truncate mt-1">
                              {message.content}
                            </div>
                            <div className="flex items-center gap-1.5 mt-1.5">
                              <Badge variant="outline" className="text-[9px] uppercase px-1 py-0 h-4">
                                {message.channel}
                              </Badge>
                              {message.type === 'MUSIC_REQUEST' && (
                                <Badge className="text-[9px] px-1 py-0 h-4 bg-purple-500 hover:bg-purple-600">
                                  PEDIDO
                                </Badge>
                              )}
                            </div>
                          </div>
                        </div>
                      </div>
                    ))
                )}
              </ScrollArea>
            </CardContent>
          </Card>

          {/* Right Panel: Selected Message view */}
          <div className="m-0">
            {selectedMessage ? (
              <Card className="md:h-[calc(100vh-220px)] flex flex-col justify-between">
                <CardHeader className="p-4 border-b">
                  <div className="flex justify-between items-start">
                    <div className="flex items-start space-x-3">
                      <Avatar className="h-10 w-10">
                        <AvatarFallback>
                          {getInitials(selectedMessage.fromName || 'Ouvinte')}
                        </AvatarFallback>
                      </Avatar>
                      <div>
                        <div className="font-semibold text-sm">
                          {selectedMessage.fromName || 'Ouvinte Anônimo'}
                        </div>
                        <div className="text-xs text-muted-foreground">
                          Canal: {selectedMessage.channel} • Telefone: {selectedMessage.from}
                        </div>
                        <div className="text-[10px] text-muted-foreground/80 mt-0.5" suppressHydrationWarning>
                          Recebida em:{' '}
                          {new Date(selectedMessage.createdAt).toLocaleString('pt-BR')}
                        </div>
                      </div>
                    </div>
                    <div className="flex space-x-1">
                      <Button variant="ghost" size="icon" className="h-8 w-8 text-destructive">
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </div>
                </CardHeader>
                <CardContent className="p-4 flex flex-col justify-between flex-1">
                  {/* Message body */}
                  <div className="flex-1 overflow-auto py-4">
                    {selectedMessage.type === 'MUSIC_REQUEST' && (
                      <div className="p-3 bg-purple-500/10 border border-purple-500/20 rounded-lg mb-4 flex items-start gap-2.5">
                        <Radio className="w-5 h-5 text-purple-500 flex-shrink-0 mt-0.5" />
                        <div>
                          <p className="text-xs font-semibold text-purple-400">
                            Pedido de Música Identificado:
                          </p>
                          <p className="text-sm font-medium text-purple-200 mt-0.5">
                            {selectedMessage.trackRequest || selectedMessage.content}
                          </p>
                        </div>
                      </div>
                    )}
                    <p className="text-base leading-relaxed text-foreground">
                      {selectedMessage.content}
                    </p>
                  </div>

                  {/* Reply text input */}
                  <div className="border-t pt-4 space-y-3">
                    <div className="flex justify-between items-center">
                      <div className="text-xs font-semibold text-muted-foreground">
                        Responder Ouvinte
                      </div>
                      <Select onValueChange={handleQuickReplyChange} defaultValue="default">
                        <SelectTrigger className="w-[200px] h-8 text-xs">
                          <SelectValue placeholder="Resposta rápida" />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="default">Escolha uma resposta rápida</SelectItem>
                          {quickReplies.map((reply, index) => (
                            <SelectItem key={index} value={`reply-${index}`}>
                              {reply}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                    <div className="flex gap-2">
                      <Textarea
                        placeholder="Digite sua resposta pública ou privada..."
                        className="flex-1 min-h-[60px] text-xs resize-none"
                        value={replyText}
                        onChange={(e) => setReplyText(e.target.value)}
                      />
                      <Button className="h-10 self-end" size="sm" onClick={handleSendReply}>
                        <Send className="h-3.5 w-3.5 mr-1.5" />
                        Responder
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ) : (
              <Card className="md:h-[calc(100vh-220px)] flex items-center justify-center text-muted-foreground text-sm">
                <div className="text-center p-6">
                  <MessageSquare className="h-10 w-10 mx-auto mb-2 text-muted-foreground/40" />
                  Nenhuma mensagem carregada ou selecionada.
                </div>
              </Card>
            )}
          </div>
        </div>
      </Tabs>
    </DashboardShell>
  )
}
