import type { ReactNode } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'

import { useAuth } from './auth/AuthContext'
import AdminPage from './pages/AdminPage'
import LoginPage from './pages/LoginPage'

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
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        path="/admin"
        element={
          <RequireAdmin>
            <AdminPage />
          </RequireAdmin>
        }
      />
      <Route path="*" element={<Navigate to="/admin" replace />} />
    </Routes>
  )
}
