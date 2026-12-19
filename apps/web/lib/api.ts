// Frontend API client — centralizes all backend calls
// Uses fetch with automatic JWT refresh

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:3001/api/v1'

type RequestOptions = {
  method?: 'GET' | 'POST' | 'PATCH' | 'PUT' | 'DELETE'
  body?: unknown
  token?: string
}

export async function apiRequest<T>(
  endpoint: string,
  options: RequestOptions = {}
): Promise<T> {
  const { method = 'GET', body, token } = options

  // Get token from localStorage if not provided
  const authToken = token || (typeof window !== 'undefined'
    ? localStorage.getItem('radiohub_token')
    : null)

  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  }

  if (authToken) {
    headers['Authorization'] = `Bearer ${authToken}`
  }

  const controller = typeof AbortController !== 'undefined' ? new AbortController() : null
  const timeoutId = controller ? setTimeout(() => controller.abort(), 10000) : null

  let response: Response
  try {
    response = await fetch(`${API_BASE}${endpoint}`, {
      method,
      headers,
      body: body ? JSON.stringify(body) : undefined,
      signal: controller ? controller.signal : undefined,
    })
  } catch (err: any) {
    if (err?.name === 'AbortError') {
      throw new Error('Tempo limite de conexão esgotado.')
    }
    throw new Error(err?.message || 'Falha de conexão com a API.')
  } finally {
    if (timeoutId) clearTimeout(timeoutId)
  }

  // Handle 401 — try to refresh token or clean up stale auth
  if (response.status === 401 && typeof window !== 'undefined') {
    const refreshToken = localStorage.getItem('radiohub_refresh_token')
    if (refreshToken) {
      try {
        const refreshRes = await fetch(`${API_BASE}/auth/refresh`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ refreshToken }),
        })

        if (refreshRes.ok) {
          const data = await refreshRes.json()
          localStorage.setItem('radiohub_token', data.accessToken)
          if (data.refreshToken) {
            localStorage.setItem('radiohub_refresh_token', data.refreshToken)
          }
          // Retry original request with new token
          return apiRequest(endpoint, { ...options, token: data.accessToken })
        }
      } catch (_) {
        // Fall through to cleanup
      }
    }

    // Refresh failed or no refresh token — clean up stale tokens
    localStorage.removeItem('radiohub_token')
    localStorage.removeItem('radiohub_refresh_token')
    localStorage.removeItem('radiohub_active_radio')

    // If not already on public/login routes, redirect to login
    if (
      !window.location.pathname.startsWith('/login') &&
      !window.location.pathname.startsWith('/register') &&
      !window.location.pathname.startsWith('/listen')
    ) {
      window.location.href = '/login'
    }

    const error = await response.json().catch(() => ({ message: 'Sessão expirada. Faça login novamente.' }))
    throw new Error(error.message || 'Sessão expirada. Faça login novamente.')
  }

  if (!response.ok) {
    const error = await response.json().catch(() => ({ message: 'Erro desconhecido' }))
    throw new Error(error.message || `HTTP ${response.status}`)
  }

  return response.json()
}

// ─── Auth ────────────────────────────────────────────────────────────────────
export const authApi = {
  login: (email: string, password: string) =>
    apiRequest<{ accessToken: string; refreshToken: string; user: any; radios: any[] }>(
      '/auth/login',
      { method: 'POST', body: { email, password } }
    ),

  register: (data: { name: string; email: string; password: string; radioName: string }) =>
    apiRequest<{ accessToken: string; refreshToken: string; user: any; radio: any }>(
      '/auth/register',
      { method: 'POST', body: data }
    ),

  logout: (refreshToken: string) =>
    apiRequest('/auth/logout', { method: 'POST', body: { refreshToken } }),

  me: () => apiRequest<{ id: string; name: string; email: string; role: string; radios: any[] }>(
    '/auth/me'
  ),
}

// ─── Radio ───────────────────────────────────────────────────────────────────
export const radioApi = {
  get: (id: string) =>
    apiRequest<any>(`/radios/${id}`),

  getStats: (radioId: string) =>
    apiRequest<{
      currentListeners: number
      listenersToday: number
      totalTracks: number
      tracksAddedThisWeek: number
      activeAdSpots: number
      programsToday: number
    }>(`/radios/${radioId}/stats`),

  update: (radioId: string, data: Record<string, unknown>) =>
    apiRequest(`/radios/${radioId}`, { method: 'PATCH', body: data }),

  uploadLogo: async (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    const token = localStorage.getItem('radiohub_token')
    const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:3001/api/v1'
    const response = await fetch(`${API_BASE}/radios/upload-logo`, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: formData,
    })
    if (!response.ok) throw new Error('Erro ao fazer upload do logo')
    return response.json()
  }
}

// ─── Analytics ───────────────────────────────────────────────────────────────
export const analyticsApi = {
  overview: () =>
    apiRequest<{
      currentListeners: number
      listenersToday: number
      listenersThisWeek: number
      peakToday: number
      tracksPlayedToday: number
      totalTracks: number
      tracksAddedThisWeek: number
      activeAdSpots: number
      programsToday: number
    }>('/analytics/overview'),

  timeline: (period: '24h' | '7d' | '30d' = '24h') =>
    apiRequest<{ timeline: Array<{ time: string; listeners: number }>; period: string }>(
      `/analytics/listeners/timeline?period=${period}`
    ),

  topTracks: (limit = 10) =>
    apiRequest<{ tracks: any[] }>(`/analytics/tracks/top?limit=${limit}`),
}

// ─── Tracks ──────────────────────────────────────────────────────────────────
export const tracksApi = {
  list: (params?: { search?: string; genre?: string; page?: number }) => {
    const qs = new URLSearchParams()
    if (params?.search) qs.set('search', params.search)
    if (params?.genre) qs.set('genre', params.genre)
    if (params?.page) qs.set('page', String(params.page))
    return apiRequest<{ data: any[]; pagination: any }>(`/tracks?${qs}`)
  },

  upload: async (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    const token = localStorage.getItem('radiohub_token')
    const response = await fetch(`${API_BASE}/tracks/upload`, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: formData,
    })
    if (!response.ok) throw new Error('Erro ao fazer upload')
    return response.json()
  },

  update: (id: string, data: Record<string, unknown>) =>
    apiRequest(`/tracks/${id}`, { method: 'PATCH', body: data }),

  delete: (id: string) =>
    apiRequest(`/tracks/${id}`, { method: 'DELETE' }),

  markPlayed: (id: string) =>
    apiRequest(`/tracks/${id}/play`, { method: 'POST' }),
}

// ─── Programs ─────────────────────────────────────────────────────────────────
export const programsApi = {
  list: () => apiRequest<{ data: any[] }>('/programs'),
  todayAgenda: () => apiRequest<{ data: any[] }>('/programs/agenda/today'),
  create: (data: Record<string, unknown>) =>
    apiRequest('/programs', { method: 'POST', body: data }),
  delete: (id: string) => apiRequest(`/programs/${id}`, { method: 'DELETE' }),
}

// ─── Messages ─────────────────────────────────────────────────────────────────
export const messagesApi = {
  list: (params?: { type?: string; unread?: boolean }) => {
    const qs = new URLSearchParams()
    if (params?.type) qs.set('type', params.type)
    if (params?.unread) qs.set('unread', 'true')
    return apiRequest<{ data: any[]; total: number }>(`/messages?${qs}`)
  },
  requests: () => apiRequest<{ data: any[] }>('/messages/requests'),
  markRead: (id: string) => apiRequest(`/messages/${id}/read`, { method: 'PATCH' }),
  reply: (id: string, text: string) => apiRequest(`/messages/${id}/reply`, { method: 'POST', body: { text } }),
}

// ─── Ads ──────────────────────────────────────────────────────────────────────
export const adsApi = {
  listAdvertisers: () => apiRequest<{ data: any[] }>('/ads/advertisers'),
  createAdvertiser: (data: { name: string; cnpj?: string; email?: string; phone?: string }) =>
    apiRequest<any>('/ads/advertisers', { method: 'POST', body: data }),
  listSpots: () => apiRequest<{ data: any[] }>('/ads/spots'),
  createSpot: (data: {
    advertiserId: string
    name: string
    audioUrl: string
    durationSec: number
    timesPerHour: number
    activeHours?: Array<{ from: string; to: string }>
    startsAt?: string
    endsAt?: string
  }) => apiRequest<any>('/ads/spots', { method: 'POST', body: data }),
  recordPlayed: (id: string, completed?: boolean) =>
    apiRequest<{ success: boolean }>(`/ads/spots/${id}/played`, { method: 'POST', body: { completed } }),
  getReport: (id: string) =>
    apiRequest<{ spot: any; report: { totalPlays: number; completedPlays: number; completionRate: string; estimatedReach: number } }>(`/ads/spots/${id}/report`),
  uploadSpot: async (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    const token = localStorage.getItem('radiohub_token')
    const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:3001/api/v1'
    const response = await fetch(`${API_BASE}/ads/upload`, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: formData,
    })
    if (!response.ok) throw new Error('Erro ao fazer upload do spot')
    return response.json()
  },
  listModerationSpots: () => apiRequest<{ data: any[] }>('/ads/spots/moderation'),
  approveSpot: (id: string) => apiRequest<{ success: boolean; data: any }>(`/ads/spots/${id}/approve`, { method: 'POST' }),
  rejectSpot: (id: string) => apiRequest<{ success: boolean }>(`/ads/spots/${id}/reject`, { method: 'POST' }),
}

// ─── Automation ───────────────────────────────────────────────────────────────
export const automationApi = {
  getStatus: () => apiRequest<{ status: 'running' | 'stopped' | 'failed'; isSimulated: boolean; pid?: number; logs: string[] }>('/automation/status'),
  start: () => apiRequest<{ success: boolean; status: string; isSimulated: boolean; pid?: number }>('/automation/start', { method: 'POST' }),
  stop: () => apiRequest<{ success: boolean; status: string }>('/automation/stop', { method: 'POST' }),
  reload: () => apiRequest<{ success: boolean; status: string; isSimulated: boolean; pid?: number }>('/automation/reload', { method: 'POST' }),
}

// ─── AI ───────────────────────────────────────────────────────────────────────
export const aiApi = {
  generateScript: (promptType: string, customVibe?: string) =>
    apiRequest<{ script: string }>('/ai/script', { method: 'POST', body: { promptType, customVibe } }),
  generateSpeech: (text: string, voiceId?: string) =>
    apiRequest<{ audioUrl: string; simulated: boolean }>('/ai/generate-speech', { method: 'POST', body: { text, voiceId } }),
  suggestNextTrack: (currentTrackId: string) =>
    apiRequest<{ track: any; reason: string }>('/ai/suggest-track', { method: 'POST', body: { currentTrackId } }),
  classifyTrack: (id: string) =>
    apiRequest<{ data: any }>(`/ai/classify-track/${id}`, { method: 'POST' }),
}

// ─── Push ─────────────────────────────────────────────────────────────────────
export const pushApi = {
  getPublicKey: () => apiRequest<{ publicKey: string }>('/push/key'),
  subscribe: (subscription: any) => apiRequest<{ success: boolean }>('/push/subscribe', { method: 'POST', body: { subscription } }),
  sendTest: (title: string, body: string, url?: string) => apiRequest<{ success: boolean; successCount: number; failureCount: number }>('/push/send-test', { method: 'POST', body: { title, body, url } }),
}

// ─── Playlists ────────────────────────────────────────────────────────────────
export const playlistApi = {
  list: () => apiRequest<any[]>('/playlists'),
  create: (name: string, rules?: string) => apiRequest<any>('/playlists', { method: 'POST', body: { name, rules } }),
  get: (id: string) => apiRequest<any>(`/playlists/${id}`),
  updateRules: (id: string, rules: string) => apiRequest<any>(`/playlists/${id}/rules`, { method: 'PUT', body: { rules } }),
  addTrack: (id: string, trackId: string) => apiRequest<any>(`/playlists/${id}/tracks`, { method: 'POST', body: { trackId } }),
  removeTrack: (id: string, trackId: string) => apiRequest<{ success: boolean }>(`/playlists/${id}/tracks/${trackId}`, { method: 'DELETE' }),
  delete: (id: string) => apiRequest<{ success: boolean }>(`/playlists/${id}`, { method: 'DELETE' }),
}

// ─── Billing ──────────────────────────────────────────────────────────────────
export const billingApi = {
  checkout: (plan: string, successUrl: string, cancelUrl: string) => 
    apiRequest<{ id: string; url: string }>('/billing/checkout', { method: 'POST', body: { plan, successUrl, cancelUrl } }),
  webhookSimulator: (sessionId: string, plan: string) => 
    apiRequest<{ success: boolean; radioId: string; plan: string }>('/billing/webhook-simulator', { method: 'POST', body: { sessionId, plan } }),
}

// ─── Developer ────────────────────────────────────────────────────────────────
export const developerApi = {
  getConfig: () => apiRequest<any>('/developer/config'),
  saveConfig: (data: { url: string; events: string[]; isActive: boolean }) => apiRequest<any>('/developer/config', { method: 'POST', body: data }),
  getLogs: () => apiRequest<any[]>('/developer/logs'),
  generateKey: () => apiRequest<{ apiKey: string }>('/developer/generate-key', { method: 'POST' }),
}
