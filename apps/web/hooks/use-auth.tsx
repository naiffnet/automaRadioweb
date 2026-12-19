'use client'

import React, { createContext, useContext, useState, useEffect, useCallback } from 'react'
import { authApi } from '@/lib/api'

interface User {
  id: string
  name: string
  email: string
  role: string
  avatar?: string
}

interface Radio {
  id: string
  name: string
  slug: string
  logo?: string
  plan: string
  role: string
}

interface AuthContextValue {
  user: User | null
  radios: Radio[]
  activeRadio: Radio | null
  isLoading: boolean
  isAuthenticated: boolean
  login: (email: string, password: string) => Promise<void>
  register: (data: {
    name: string
    email: string
    password: string
    radioName: string
  }) => Promise<void>
  logout: () => Promise<void>
  setActiveRadio: (radio: Radio) => void
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [radios, setRadios] = useState<Radio[]>([])
  const [activeRadio, setActiveRadioState] = useState<Radio | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  // Load current user on mount
  useEffect(() => {
    const token = localStorage.getItem('radiohub_token')
    if (!token) {
      setIsLoading(false)
      return
    }

    authApi
      .me()
      .then((data) => {
        setUser({ id: data.id, name: data.name, email: data.email, role: data.role })
        setRadios(data.radios || [])
        if (data.radios?.[0]) {
          const saved = localStorage.getItem('radiohub_active_radio')
          const savedRadio = saved ? data.radios.find((r: Radio) => r.id === saved) : null
          setActiveRadioState(savedRadio || data.radios[0])
        }
      })
      .catch(() => {
        localStorage.removeItem('radiohub_token')
        localStorage.removeItem('radiohub_refresh_token')
      })
      .finally(() => setIsLoading(false))
  }, [])

  const login = useCallback(async (email: string, password: string) => {
    const data = await authApi.login(email, password)
    localStorage.setItem('radiohub_token', data.accessToken)
    localStorage.setItem('radiohub_refresh_token', data.refreshToken)
    setUser(data.user)
    setRadios(data.radios || [])
    if (data.radios?.[0]) {
      setActiveRadioState(data.radios[0])
      localStorage.setItem('radiohub_active_radio', data.radios[0].id)
    }
  }, [])

  const register = useCallback(
    async (formData: { name: string; email: string; password: string; radioName: string }) => {
      const data = await authApi.register(formData)
      localStorage.setItem('radiohub_token', data.accessToken)
      localStorage.setItem('radiohub_refresh_token', data.refreshToken)
      setUser(data.user)
      const radio = { ...data.radio, role: 'OWNER', plan: 'STARTER' }
      setRadios([radio])
      setActiveRadioState(radio)
      localStorage.setItem('radiohub_active_radio', radio.id)
    },
    []
  )

  const logout = useCallback(async () => {
    const refreshToken = localStorage.getItem('radiohub_refresh_token')
    if (refreshToken) {
      await authApi.logout(refreshToken).catch(() => {})
    }
    localStorage.clear()
    setUser(null)
    setRadios([])
    setActiveRadioState(null)
    window.location.href = '/login'
  }, [])

  const setActiveRadio = useCallback((radio: Radio) => {
    setActiveRadioState(radio)
    localStorage.setItem('radiohub_active_radio', radio.id)
  }, [])

  return (
    <AuthContext.Provider
      value={{
        user,
        radios,
        activeRadio,
        isLoading,
        isAuthenticated: !!user,
        login,
        register,
        logout,
        setActiveRadio,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}
