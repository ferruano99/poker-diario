import type { ReactNode } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'

import { useAuth } from './auth/AuthContext'
import Layout from './components/Layout'
import { DayNavProvider } from './hooks/DayNavContext'
import AdminPage from './pages/AdminPage'
import ApuntesPage from './pages/ApuntesPage'
import CooldownPage from './pages/CooldownPage'
import DashboardPage from './pages/DashboardPage'
import ConfigPage from './pages/ConfigPage'
import HistorialPage from './pages/HistorialPage'
import DireccionPage from './pages/DireccionPage'
import LoginPage from './pages/LoginPage'
import MesPage from './pages/MesPage'
import WarmupPage from './pages/WarmupPage'

function RequireAuth({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth()

  if (loading) return <p style={{ padding: '2rem' }}>Cargando…</p>
  if (!user) return <Navigate to="/login" replace />
  return <>{children}</>
}

function RequireAdmin({ children }: { children: ReactNode }) {
  const { user, loading, logout } = useAuth()

  if (loading) return <p style={{ padding: '2rem' }}>Cargando…</p>
  if (!user) return <Navigate to="/login" replace />
  if (user.role !== 'admin') {
    return (
      <main style={{ maxWidth: 360, margin: '10vh auto', padding: '0 1rem' }}>
        <p>Esta cuenta no tiene permisos de administración.</p>
        <button onClick={logout}>Salir</button>
      </main>
    )
  }
  return <>{children}</>
}

export default function App() {
  return (
    <DayNavProvider>
      <AppRoutes />
    </DayNavProvider>
  )
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        path="/"
        element={
          <RequireAuth>
            <Layout>
              <DashboardPage />
            </Layout>
          </RequireAuth>
        }
      />
      <Route
        path="/mes"
        element={
          <RequireAuth>
            <Layout>
              <MesPage />
            </Layout>
          </RequireAuth>
        }
      />
      <Route
        path="/direccion"
        element={
          <RequireAuth>
            <Layout>
              <DireccionPage />
            </Layout>
          </RequireAuth>
        }
      />
      <Route
        path="/historial"
        element={
          <RequireAuth>
            <Layout>
              <HistorialPage />
            </Layout>
          </RequireAuth>
        }
      />
      <Route
        path="/warmup"
        element={
          <RequireAuth>
            <Layout>
              <WarmupPage />
            </Layout>
          </RequireAuth>
        }
      />
      <Route
        path="/cooldown"
        element={
          <RequireAuth>
            <Layout>
              <CooldownPage />
            </Layout>
          </RequireAuth>
        }
      />
      <Route
        path="/apuntes"
        element={
          <RequireAuth>
            <Layout>
              <ApuntesPage />
            </Layout>
          </RequireAuth>
        }
      />
      <Route
        path="/config"
        element={
          <RequireAuth>
            <Layout>
              <ConfigPage />
            </Layout>
          </RequireAuth>
        }
      />
      <Route
        path="/admin"
        element={
          <RequireAdmin>
            <AdminPage />
          </RequireAdmin>
        }
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
