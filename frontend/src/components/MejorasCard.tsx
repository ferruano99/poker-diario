import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { ApiError, api } from '../lib/api'
import { dateStr, fmtDay } from '../lib/dates'

// Tarjeta "A mejorar" del Dashboard legacy: lista de mejoras pendientes
// (las archivadas desaparecen), ✓ para archivar, × para borrar.
export default function MejorasCard() {
  const queryClient = useQueryClient()
  const [texto, setTexto] = useState('')

  const { data, isLoading, error } = useQuery({
    queryKey: ['mejoras', 'activas'],
    queryFn: () => api.listMejoras(false),
  })

  function invalidate(): void {
    void queryClient.invalidateQueries({ queryKey: ['mejoras'] })
  }

  const addMut = useMutation({
    mutationFn: (t: string) => api.addMejora(t, dateStr(0)),
    onSuccess: () => {
      setTexto('')
      invalidate()
    },
  })
  const archiveMut = useMutation({
    mutationFn: (id: number) => api.setMejoraArchived(id, true),
    onSuccess: invalidate,
  })
  const deleteMut = useMutation({
    mutationFn: (id: number) => api.deleteMejora(id),
    onSuccess: invalidate,
  })

  function onAdd(): void {
    const t = texto.trim()
    if (!t) return
    addMut.mutate(t)
  }

  const mejoras = data ?? []

  return (
    <div className="card" id="dash-card-mejoras">
      <div className="card-head">
        <div className="card-head-icon">🛠️</div>
        <h2>A mejorar</h2>
        <span className="card-head-note">pendiente</span>
      </div>

      <div className="card-body">
        {isLoading && <p>Cargando…</p>}
        {error && (
          <p className="alert" role="alert">
            {error instanceof ApiError ? error.message : 'No se pudieron cargar las mejoras'}
          </p>
        )}

        {!isLoading && !error && mejoras.length === 0 && (
          <div className="empty">Nada pendiente 🎉</div>
        )}

        {mejoras.map((m) => (
          <div key={m.id} className="mejora-item">
            <div className="mi-icon">⚠️</div>
            <div className="mi-text">
              {m.texto}
              <div className="mi-src">
                {m.from_cooldown ? `📋 ${fmtDay(m.fecha)}` : '✍️ Manual'}
              </div>
            </div>
            <button
              className="mi-archive"
              title="Marcar como trabajado"
              disabled={archiveMut.isPending}
              onClick={() => archiveMut.mutate(m.id)}
            >
              ✓
            </button>
            <button
              className="mi-del"
              title="Borrar"
              disabled={deleteMut.isPending}
              onClick={() => deleteMut.mutate(m.id)}
            >
              ×
            </button>
          </div>
        ))}

        <div className="add-row">
          <input
            type="text"
            placeholder="Añadir algo a mejorar..."
            value={texto}
            onChange={(e) => setTexto(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') onAdd()
            }}
            aria-label="Añadir algo a mejorar"
          />
          <button className="btn btn-sm btn-p" disabled={addMut.isPending} onClick={onAdd}>
            +
          </button>
        </div>
      </div>
    </div>
  )
}
