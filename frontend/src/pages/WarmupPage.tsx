import { useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import {
  ApiError,
  api,
  type Habit,
  type HabitTipo,
  type SessionOut,
} from '../lib/api'

const RING_C = 131.9 // circunferencia del anillo (r = 21)

function dateStr(offset: number): string {
  const d = new Date()
  d.setDate(d.getDate() + offset)
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

function fmtDay(str: string): string {
  const d = new Date(str + 'T12:00:00')
  const base = d.toLocaleDateString('es-ES', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
  })
  if (str === dateStr(0)) return 'Hoy · ' + base
  if (str === dateStr(-1)) return 'Ayer · ' + base
  return d.toLocaleDateString('es-ES', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  })
}

export default function WarmupPage() {
  const queryClient = useQueryClient()
  const [dayOffset, setDayOffset] = useState(0)
  const [sessIdx, setSessIdx] = useState(0)

  const fecha = dateStr(dayOffset)
  const sessionsKey = ['sessions', fecha]

  const { data, isLoading, error } = useQuery({
    queryKey: sessionsKey,
    queryFn: () => api.getDaySessions(fecha),
  })

  const invalidate = () =>
    queryClient.invalidateQueries({ queryKey: sessionsKey })

  const addHabit = useMutation({
    mutationFn: ({ sessionId, tipo, texto }: { sessionId: number; tipo: HabitTipo; texto: string }) =>
      api.addHabit(sessionId, tipo, texto),
    onSuccess: invalidate,
  })
  const toggleHabit = useMutation({
    mutationFn: ({ sessionId, habitId, done }: { sessionId: number; habitId: number; done: boolean }) =>
      api.toggleHabit(sessionId, habitId, done),
    onSuccess: invalidate,
  })
  const deleteHabit = useMutation({
    mutationFn: ({ sessionId, habitId }: { sessionId: number; habitId: number }) =>
      api.deleteHabit(sessionId, habitId),
    onSuccess: invalidate,
  })
  const saveSession = useMutation({
    mutationFn: (sessionId: number) => api.saveSession(sessionId),
    onSuccess: invalidate,
  })
  const createSession = useMutation({
    mutationFn: () => api.createSession(fecha),
    onSuccess: (created) => {
      setSessIdx(created.indice)
      invalidate()
    },
  })
  const deleteSession = useMutation({
    mutationFn: (sessionId: number) => api.deleteSession(sessionId),
    onSuccess: () => {
      setSessIdx((i) => Math.max(0, i - 1))
      invalidate()
    },
  })

  function changeDay(delta: number): void {
    setDayOffset((o) => o + delta)
    setSessIdx(0)
  }

  const sessions = data ?? []
  const idx = Math.min(sessIdx, Math.max(0, sessions.length - 1))
  const session: SessionOut | undefined = sessions[idx]

  const mutating =
    addHabit.isPending ||
    toggleHabit.isPending ||
    deleteHabit.isPending ||
    saveSession.isPending

  const mutationError = [
    addHabit,
    toggleHabit,
    deleteHabit,
    saveSession,
    createSession,
    deleteSession,
  ].find((m) => m.isError)?.error

  const allHabits = session?.habits ?? []
  const done = allHabits.filter((h) => h.done).length
  const total = allHabits.length
  const pct = total ? done / total : 0

  return (
    <div>
      <div className="date-nav">
        <button onClick={() => changeDay(-1)} aria-label="Día anterior">
          ‹
        </button>
        <span className="dlabel">{fmtDay(fecha)}</span>
        <button
          className="today-btn"
          onClick={() => {
            setDayOffset(0)
            setSessIdx(0)
          }}
        >
          Hoy
        </button>
        <button onClick={() => changeDay(1)} aria-label="Día siguiente">
          ›
        </button>
      </div>

      {isLoading && <p>Cargando…</p>}
      {error && (
        <p className="alert" role="alert">
          {error instanceof ApiError ? error.message : 'No se pudo cargar el warmup'}
        </p>
      )}
      {mutationError && (
        <p className="alert" role="alert">
          {mutationError instanceof ApiError
            ? mutationError.message
            : 'No se pudo guardar el cambio'}
        </p>
      )}

      {session && (
        <>
          <div className="session-bar">
            <span className="slabel">Sesión:</span>
            {sessions.map((s, i) => (
              <button
                key={s.id}
                className={`sess-btn ${i === idx ? 'active' : ''}`}
                onClick={() => setSessIdx(i)}
              >
                Sesión {i + 1}
              </button>
            ))}
            <button
              className="sess-new-btn"
              disabled={createSession.isPending}
              onClick={() => createSession.mutate()}
            >
              ➕ Nueva sesión
            </button>
            {sessions.length > 1 && (
              <button
                className="sess-del-btn"
                title="Borrar esta sesión"
                disabled={deleteSession.isPending}
                onClick={() => {
                  if (window.confirm(`¿Borrar sesión ${idx + 1}? Se perderán sus datos.`)) {
                    deleteSession.mutate(session.id)
                  }
                }}
              >
                ✕
              </button>
            )}
          </div>

          <div className="ring-wrap">
            <svg className="ring-svg" width="52" height="52" viewBox="0 0 52 52">
              <circle className="ring-bg" cx="26" cy="26" r="21" />
              <circle
                className="ring-fill"
                cx="26"
                cy="26"
                r="21"
                strokeDasharray={RING_C}
                strokeDashoffset={RING_C - RING_C * pct}
              />
            </svg>
            <div>
              <div className="ring-num">
                {done} / {total}
              </div>
              <div className="ring-sub">objetivos completados</div>
            </div>
          </div>

          <div className="def-box">
            <span>🎯</span>
            <span>
              <strong>Objetivo</strong> — depende 100% de ti. Ej: hacer la meditación de
              warmup, estudiar 1 mano, leer la identidad ideal.
            </span>
          </div>

          <div className="two-col">
            <HabitColumn
              tipo="mental"
              icon="🧠"
              title="Mental"
              placeholder="Ej: Meditación 10 min, leer identidad ideal…"
              habits={allHabits.filter((h) => h.tipo === 'mental')}
              disabled={mutating}
              onAdd={(texto) => addHabit.mutate({ sessionId: session.id, tipo: 'mental', texto })}
              onToggle={(h) =>
                toggleHabit.mutate({ sessionId: session.id, habitId: h.id, done: !h.done })
              }
              onDelete={(h) => deleteHabit.mutate({ sessionId: session.id, habitId: h.id })}
            />
            <HabitColumn
              tipo="estudio"
              icon="📚"
              title="Estudio"
              placeholder="Ej: Revisar 1 mano con solver…"
              habits={allHabits.filter((h) => h.tipo === 'estudio')}
              disabled={mutating}
              onAdd={(texto) => addHabit.mutate({ sessionId: session.id, tipo: 'estudio', texto })}
              onToggle={(h) =>
                toggleHabit.mutate({ sessionId: session.id, habitId: h.id, done: !h.done })
              }
              onDelete={(h) => deleteHabit.mutate({ sessionId: session.id, habitId: h.id })}
            />
          </div>

          <div className="btn-row">
            <button
              className="btn btn-p"
              disabled={saveSession.isPending}
              onClick={() => saveSession.mutate(session.id)}
            >
              💾 {session.saved ? 'Warmup guardado ✓' : 'Guardar warmup'}
            </button>
          </div>
        </>
      )}
    </div>
  )
}

function HabitColumn({
  tipo,
  icon,
  title,
  placeholder,
  habits,
  disabled,
  onAdd,
  onToggle,
  onDelete,
}: {
  tipo: HabitTipo
  icon: string
  title: string
  placeholder: string
  habits: Habit[]
  disabled: boolean
  onAdd: (texto: string) => void
  onToggle: (habit: Habit) => void
  onDelete: (habit: Habit) => void
}) {
  const [texto, setTexto] = useState('')

  function submit(e: FormEvent): void {
    e.preventDefault()
    const value = texto.trim()
    if (!value) return
    onAdd(value)
    setTexto('')
  }

  return (
    <div className="card">
      <div className="card-head">
        <div className="card-head-icon">{icon}</div>
        <h2>{title}</h2>
      </div>
      <div>
        {habits.length === 0 ? (
          <div className="empty">Sin objetivos — añade uno</div>
        ) : (
          habits.map((h) => (
            <div key={h.id} className={`habit-item ${h.done ? 'done' : ''}`}>
              <input
                type="checkbox"
                checked={h.done}
                disabled={disabled}
                onChange={() => onToggle(h)}
              />
              <span className="hl">{h.texto}</span>
              <button
                className="del"
                aria-label="Borrar objetivo"
                disabled={disabled}
                onClick={() => onDelete(h)}
              >
                ×
              </button>
            </div>
          ))
        )}
      </div>
      <form className="add-row" onSubmit={submit}>
        <input
          type="text"
          value={texto}
          placeholder={placeholder}
          onChange={(e) => setTexto(e.target.value)}
          aria-label={`Añadir objetivo de ${tipo}`}
        />
        <button className="btn btn-sm btn-p" type="submit">
          +
        </button>
      </form>
    </div>
  )
}
