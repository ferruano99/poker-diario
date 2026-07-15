import { useState, type FormEvent } from 'react'
import { useMutation } from '@tanstack/react-query'

import { useAuth } from '../auth/AuthContext'
import DateNav from '../components/DateNav'
import FraseCard from '../components/FraseCard'
import SessionBar from '../components/SessionBar'
import { useDaySessions } from '../hooks/useDaySessions'
import { ApiError, api, type Habit, type HabitTipo } from '../lib/api'

const RING_C = 131.9 // circunferencia del anillo (r = 21)

export default function WarmupPage() {
  const day = useDaySessions()
  const { session } = day
  const { refreshUser } = useAuth()

  const addHabit = useMutation({
    mutationFn: ({ sessionId, tipo, texto }: { sessionId: number; tipo: HabitTipo; texto: string }) =>
      api.addHabit(sessionId, tipo, texto),
    onSuccess: day.invalidate,
  })
  const toggleHabit = useMutation({
    mutationFn: ({ sessionId, habitId, done }: { sessionId: number; habitId: number; done: boolean }) =>
      api.toggleHabit(sessionId, habitId, done),
    onSuccess: day.invalidate,
  })
  const deleteHabit = useMutation({
    mutationFn: ({ sessionId, habitId }: { sessionId: number; habitId: number }) =>
      api.deleteHabit(sessionId, habitId),
    onSuccess: day.invalidate,
  })
  const saveSession = useMutation({
    mutationFn: (sessionId: number) => api.saveSession(sessionId),
    // Guardar el warmup puede cambiar la racha (spec §4: en settings del usuario).
    onSuccess: () => {
      day.invalidate()
      void refreshUser()
    },
  })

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
    day.createSession,
    day.deleteSession,
  ].find((m) => m.isError)?.error

  const allHabits = session?.habits ?? []
  const done = allHabits.filter((h) => h.done).length
  const total = allHabits.length
  const pct = total ? done / total : 0

  return (
    <div>
      <DateNav fecha={day.fecha} onChangeDay={day.changeDay} onToday={day.goToday} />

      {day.isLoading && <p>Cargando…</p>}
      {day.error && (
        <p className="alert" role="alert">
          {day.error instanceof ApiError ? day.error.message : 'No se pudo cargar el warmup'}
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
          <SessionBar
            sessions={day.sessions}
            idx={day.idx}
            onSelect={day.selectSession}
            onCreate={() => day.createSession.mutate()}
            onDelete={(id) => day.deleteSession.mutate(id)}
            creating={day.createSession.isPending}
            deleting={day.deleteSession.isPending}
          />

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

          <div style={{ marginTop: 14 }}>
            <FraseCard />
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
        <button className="btn btn-sm btn-p" type="submit" disabled={disabled}>
          +
        </button>
      </form>
    </div>
  )
}
