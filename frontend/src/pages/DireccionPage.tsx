import { useEffect, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { ApiError, api } from '../lib/api'
import { dateStr } from '../lib/dates'

/** Badge de fecha objetivo: colores y texto del legacy según días restantes. */
function fechaBadge(fechaObjetivo: string): { texto: string; color: string; bg: string } {
  const hoy = new Date(dateStr(0) + 'T12:00:00')
  const objetivo = new Date(fechaObjetivo + 'T12:00:00')
  const daysLeft = Math.ceil((objetivo.getTime() - hoy.getTime()) / 86400000)

  const color = daysLeft < 0 ? '#b91c1c' : daysLeft <= 30 ? '#b45309' : '#15803d'
  const bg = daysLeft < 0 ? '#fee2e2' : daysLeft <= 30 ? '#fef3c7' : '#dcfce7'
  const label =
    daysLeft < 0
      ? `Venció hace ${-daysLeft}d`
      : daysLeft === 0
        ? '¡Hoy!'
        : `${daysLeft}d restantes`
  const fmtFecha = objetivo.toLocaleDateString('es-ES', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  })
  return { texto: `🎯 ${fmtFecha} · ${label}`, color, bg }
}

export default function DireccionPage() {
  const queryClient = useQueryClient()

  const { data, isLoading, error } = useQuery({
    queryKey: ['direction'],
    queryFn: () => api.getDirection(),
  })

  const [texto, setTexto] = useState('')
  const [porqueItem, setPorqueItem] = useState('')
  const [fechaObjetivo, setFechaObjetivo] = useState('')
  const [porqueGlobal, setPorqueGlobal] = useState('')

  useEffect(() => {
    if (data) setPorqueGlobal(data.porque)
  }, [data])

  function invalidate(): void {
    void queryClient.invalidateQueries({ queryKey: ['direction'] })
  }

  const addMut = useMutation({
    mutationFn: () => api.addDirectionItem(texto.trim(), porqueItem.trim(), fechaObjetivo || null),
    onSuccess: () => {
      setTexto('')
      setPorqueItem('')
      setFechaObjetivo('')
      invalidate()
    },
  })
  const deleteMut = useMutation({
    mutationFn: (id: number) => api.deleteDirectionItem(id),
    onSuccess: invalidate,
  })
  const saveMut = useMutation({
    mutationFn: () => api.saveDirection(porqueGlobal),
    onSuccess: (result) => {
      queryClient.setQueryData(['direction'], result)
      void queryClient.invalidateQueries({ queryKey: ['direction-snapshots'] })
    },
  })

  function onAdd(): void {
    if (!texto.trim()) return
    addMut.mutate()
  }

  const items = data?.items ?? []

  return (
    <div>
      <div className="def-box dir">
        <span>🧭</span>
        <span>
          <strong>Dirección</strong> — hacia dónde vas. No está en tu mano, no tiene fecha
          fija. Tus objetivos diarios y mensuales te acercan a ella. No se "completa" con un
          tick.
        </span>
      </div>

      {error && (
        <p className="alert" role="alert">
          {error instanceof ApiError ? error.message : 'No se pudo cargar la dirección'}
        </p>
      )}

      <div className="dir-card">
        <div className="dir-card-head">
          <div style={{ fontSize: 20 }}>🌟</div>
          <h3>Mi dirección en el poker</h3>
        </div>
        <div className="dir-card-body">
          {isLoading && <p>Cargando…</p>}

          {!isLoading && items.length === 0 && (
            <div className="empty">Sin dirección aún — añade la tuya abajo</div>
          )}

          {items.map((item) => (
            <div key={item.id} className="dir-item">
              <div className="di">🧭</div>
              <div className="dt">
                <div className="dtitle">{item.texto}</div>
                {item.porque && <div className="dwhy">{item.porque}</div>}
                {item.fecha_objetivo &&
                  (() => {
                    const badge = fechaBadge(item.fecha_objetivo)
                    return (
                      <span
                        className="dir-fecha-badge"
                        style={{ background: badge.bg, color: badge.color }}
                      >
                        {badge.texto}
                      </span>
                    )
                  })()}
                <div className="dwhy" style={{ color: '#9ca3af', marginTop: 4 }}>
                  Añadida: {item.fecha}
                </div>
              </div>
              <button
                className="del"
                title="Borrar"
                disabled={deleteMut.isPending}
                onClick={() => deleteMut.mutate(item.id)}
              >
                ×
              </button>
            </div>
          ))}

          <div className="dir-add">
            <input
              type="text"
              placeholder="Ej: Asentarme en NL500..."
              value={texto}
              onChange={(e) => setTexto(e.target.value)}
              aria-label="Dirección"
            />
            <textarea
              rows={2}
              placeholder="¿Por qué esta dirección? ¿Qué significa para ti conseguirlo?"
              value={porqueItem}
              onChange={(e) => setPorqueItem(e.target.value)}
              aria-label="Por qué esta dirección"
            />
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <label
                style={{
                  fontSize: 11,
                  fontWeight: 600,
                  color: '#6b7280',
                  whiteSpace: 'nowrap',
                }}
              >
                Fecha objetivo:
              </label>
              <input
                type="date"
                value={fechaObjetivo}
                onChange={(e) => setFechaObjetivo(e.target.value)}
                style={{
                  border: '1px solid var(--border)',
                  borderRadius: 8,
                  padding: '6px 10px',
                  fontSize: 13,
                  fontFamily: 'inherit',
                  background: '#fafafa',
                  flex: 1,
                }}
              />
            </div>
            <button
              className="btn btn-sm btn-p"
              style={{ alignSelf: 'flex-start' }}
              disabled={addMut.isPending}
              onClick={onAdd}
            >
              + Añadir dirección
            </button>
          </div>
          {addMut.isError && (
            <p className="alert" role="alert">
              {addMut.error instanceof ApiError
                ? addMut.error.message
                : 'No se pudo añadir la dirección'}
            </p>
          )}
        </div>
      </div>

      <div className="card" style={{ marginTop: 4 }}>
        <div className="card-head">
          <div className="card-head-icon">💡</div>
          <h2>Recordatorio</h2>
        </div>
        <div className="card-body">
          <div className="cool-field">
            <label htmlFor="dir-porque">¿Por qué juegas al poker? ¿Qué te mueve?</label>
            <textarea
              id="dir-porque"
              rows={3}
              value={porqueGlobal}
              onChange={(e) => setPorqueGlobal(e.target.value)}
              placeholder="Ej: La libertad financiera que me puede dar, el reto intelectual, demostrarme que puedo vivir de ello..."
            />
          </div>
          <div className="btn-row">
            <button
              className="btn btn-p"
              disabled={saveMut.isPending}
              onClick={() => saveMut.mutate()}
            >
              💾 Guardar
            </button>
          </div>
          {saveMut.isError && (
            <p className="alert" role="alert">
              {saveMut.error instanceof ApiError
                ? saveMut.error.message
                : 'No se pudo guardar'}
            </p>
          )}
        </div>
      </div>
    </div>
  )
}
