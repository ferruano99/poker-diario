import type { CSSProperties } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { useAuth } from '../auth/AuthContext'
import {
  ApiError,
  api,
  type Plan,
  type Role,
  type UserOut,
  type UserPatch,
} from '../lib/api'

const PLANS: Plan[] = ['free', 'basic', 'full']
const ROLES: Role[] = ['user', 'admin']
const USERS_KEY = ['admin', 'users']

export default function AdminPage() {
  const { user, logout } = useAuth()
  const queryClient = useQueryClient()

  const { data, isLoading, error } = useQuery({
    queryKey: USERS_KEY,
    queryFn: () => api.listUsers(),
  })

  const mutation = useMutation({
    mutationFn: ({ id, patch }: { id: number; patch: UserPatch }) =>
      api.updateUser(id, patch),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: USERS_KEY }),
  })

  const cellStyle: CSSProperties = {
    padding: '6px 10px',
    borderBottom: '1px solid #ddd',
    textAlign: 'left',
  }

  return (
    <main style={{ maxWidth: 900, margin: '2rem auto', padding: '0 1rem' }}>
      <header style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline' }}>
        <h1>Administración de usuarios</h1>
        <span>
          {user?.email} · <button onClick={logout}>Salir</button>
        </span>
      </header>

      {mutation.isError && (
        <p role="alert" style={{ color: 'crimson' }}>
          {mutation.error instanceof ApiError
            ? mutation.error.message
            : 'No se pudo actualizar el usuario'}
        </p>
      )}

      {isLoading && <p>Cargando…</p>}
      {error && (
        <p role="alert" style={{ color: 'crimson' }}>
          {error instanceof ApiError ? error.message : 'No se pudieron cargar los usuarios'}
        </p>
      )}

      {data && (
        <>
          <p>{data.total} usuario(s)</p>
          <table style={{ borderCollapse: 'collapse', width: '100%' }}>
            <thead>
              <tr>
                <th style={cellStyle}>ID</th>
                <th style={cellStyle}>Email</th>
                <th style={cellStyle}>Plan</th>
                <th style={cellStyle}>Rol</th>
                <th style={cellStyle}>Activo</th>
              </tr>
            </thead>
            <tbody>
              {data.items.map((u) => (
                <UserRow
                  key={u.id}
                  u={u}
                  cellStyle={cellStyle}
                  disabled={mutation.isPending}
                  onPatch={(patch) => mutation.mutate({ id: u.id, patch })}
                />
              ))}
            </tbody>
          </table>
        </>
      )}
    </main>
  )
}

function UserRow({
  u,
  cellStyle,
  disabled,
  onPatch,
}: {
  u: UserOut
  cellStyle: CSSProperties
  disabled: boolean
  onPatch: (patch: UserPatch) => void
}) {
  return (
    <tr>
      <td style={cellStyle}>{u.id}</td>
      <td style={cellStyle}>{u.email}</td>
      <td style={cellStyle}>
        <select
          value={u.plan}
          disabled={disabled}
          onChange={(e) => onPatch({ plan: e.target.value as Plan })}
        >
          {PLANS.map((p) => (
            <option key={p} value={p}>
              {p}
            </option>
          ))}
        </select>
      </td>
      <td style={cellStyle}>
        <select
          value={u.role}
          disabled={disabled}
          onChange={(e) => onPatch({ role: e.target.value as Role })}
        >
          {ROLES.map((r) => (
            <option key={r} value={r}>
              {r}
            </option>
          ))}
        </select>
      </td>
      <td style={cellStyle}>
        <input
          type="checkbox"
          checked={u.activo}
          disabled={disabled}
          onChange={(e) => onPatch({ activo: e.target.checked })}
        />
      </td>
    </tr>
  )
}
