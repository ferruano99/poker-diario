import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'

import { api, tokenStore, type UserOut } from '../lib/api'

interface AuthState {
  user: UserOut | null
  loading: boolean
  login: (email: string, password: string) => Promise<UserOut>
  logout: () => void
  refreshUser: () => Promise<void>
}

const AuthContext = createContext<AuthState | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserOut | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!tokenStore.access) {
      setLoading(false)
      return
    }
    api
      .me()
      .then(setUser)
      .catch(() => tokenStore.clear())
      .finally(() => setLoading(false))
  }, [])

  async function login(email: string, password: string): Promise<UserOut> {
    const tokens = await api.login(email, password)
    tokenStore.set(tokens)
    const me = await api.me()
    setUser(me)
    return me
  }

  function logout(): void {
    tokenStore.clear()
    setUser(null)
  }

  async function refreshUser(): Promise<void> {
    if (!tokenStore.access) return
    setUser(await api.me())
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth debe usarse dentro de <AuthProvider>')
  return ctx
}
