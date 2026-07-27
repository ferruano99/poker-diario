import type { ReactNode } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'

import { useAuth } from '../auth/AuthContext'
import { useDarkMode } from '../hooks/useDarkMode'

interface NavLink {
  to: string
  label: string
  adminOnly?: boolean
}

// Añadir aquí las vistas de siguientes slices (Apuntes…).
const LINKS: NavLink[] = [
  { to: '/', label: '📊 Dashboard' },
  { to: '/warmup', label: '🔥 Warmup' },
  { to: '/cooldown', label: '❄️ Cooldown' },
  { to: '/mes', label: '🎯 Mes' },
  { to: '/direccion', label: '🧭 Dirección' },
  { to: '/historial', label: '📋 Historial' },
  { to: '/config', label: '⚙️ Config' },
  { to: '/admin', label: '🛠 Admin', adminOnly: true },
]

export default function Layout({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const { pathname } = useLocation()
  // Layout está siempre montado en rutas autenticadas: aplica la clase
  // `dark` desde el primer render tras el login, no solo al visitar Config.
  useDarkMode()

  const links = LINKS.filter((l) => !l.adminOnly || user?.role === 'admin')

  return (
    <div className="shell">
      <nav className="shell-nav">
        <span className="shell-brand">♠ Poker Diario</span>
        {links.map((l) => (
          <button
            key={l.to}
            className={`nav-item ${pathname === l.to ? 'active' : ''}`}
            onClick={() => navigate(l.to)}
          >
            {l.label}
          </button>
        ))}
        <span className="spacer" />
        <span className="nav-email">{user?.email}</span>
        <button className="nav-item" onClick={logout}>
          Salir
        </button>
      </nav>
      <main className="shell-content">{children}</main>
    </div>
  )
}
