import { useEffect, useRef, useState, type FormEvent } from 'react'
import { useMutation } from '@tanstack/react-query'

import DateNav from '../components/DateNav'
import SessionBar from '../components/SessionBar'
import { useDaySessions } from '../hooks/useDaySessions'
import { ApiError, api, type Cooldown } from '../lib/api'

const RATINGS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]

function emptyCooldown(): Cooldown {
  return { rating: null, energy: null, bien: '', error: '', manana: '' }
}

export default function CooldownPage() {
  const day = useDaySessions()
  const { session } = day

  // La reflexión se edita en local y se persiste al guardar. Se rehidrata
  // cuando cambia la sesión seleccionada (no en cada refetch de la misma).
  const [form, setForm] = useState<Cooldown>(emptyCooldown())
  const loadedId = useRef<number | null>(null)
  useEffect(() => {
    if (session && session.id !== loadedId.current) {
      loadedId.current = session.id
      setForm(session.cooldown ?? emptyCooldown())
    }
  }, [session])

  const [extraInput, setExtraInput] = useState('')

  const addExtra = useMutation({
    mutationFn: ({ sessionId, texto }: { sessionId: number; texto: string }) =>
      api.addHabit(sessionId, 'cool_extra', texto),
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
  const saveCooldown = useMutation({
    mutationFn: ({ sessionId, cooldown }: { sessionId: number; cooldown: Cooldown }) =>
      api.putCooldown(sessionId, cooldown),
    onSuccess: day.invalidate,
  })

  const mutating = addExtra.isPending || toggleHabit.isPending || deleteHabit.isPending

  const mutationError = [
    addExtra,
    toggleHabit,
    deleteHabit,
    saveCooldown,
    day.createSession,
    day.deleteSession,
  ].find((m) => m.isError)?.error

  const habits = session?.habits ?? []
  const warmHabits = habits.filter((h) => h.tipo === 'mental' || h.tipo === 'estudio')
  const extraHabits = habits.filter((h) => h.tipo === 'cool_extra')

  function submitExtra(e: FormEvent): void {
    e.preventDefault()
    const value = extraInput.trim()
    if (!value || !session) return
    addExtra.mutate({ sessionId: session.id, texto: value })
    setExtraInput('')
  }

  return (
    <div>
      <DateNav fecha={day.fecha} onChangeDay={day.changeDay} onToday={day.goToday} />

      {day.isLoading && <p>Cargando…</p>}
      {day.error && (
        <p className="alert" role="alert">
          {day.error instanceof ApiError ? day.error.message : 'No se pudo cargar el cooldown'}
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

          <div className="def-box">
            <span>❄️</span>
            <span>
              Cierra la sesión. Ticka lo que has cumplido y reflexiona brevemente para no
              repetir errores.
            </span>
          </div>

          <div className="card">
            <div className="card-head">
              <div className="card-head-icon">✅</div>
              <h2>Resumen del warmup</h2>
            </div>
            <div>
              {warmHabits.length === 0 ? (
                <div className="empty">Haz el warmup primero para ver el resumen aquí</div>
              ) : (
                warmHabits.map((h) => (
                  <div
                    key={h.id}
                    className={`habit-item ${h.done ? 'done' : ''}`}
                    style={{ cursor: 'default' }}
                  >
                    <span>{h.done ? '✅' : '⬜'}</span>
                    <span className="hl">{h.texto}</span>
                  </div>
                ))
              )}

              <div className="cool-subhead">Notas extra de esta sesión</div>
              {extraHabits.length === 0 ? (
                <div className="empty">Sin notas extra — añade algo específico de esta sesión</div>
              ) : (
                extraHabits.map((h) => (
                  <div key={h.id} className={`habit-item ${h.done ? 'done' : ''}`}>
                    <input
                      type="checkbox"
                      checked={h.done}
                      disabled={mutating}
                      onChange={() =>
                        toggleHabit.mutate({
                          sessionId: session.id,
                          habitId: h.id,
                          done: !h.done,
                        })
                      }
                    />
                    <span className="hl">{h.texto}</span>
                    <button
                      className="del"
                      aria-label="Borrar nota extra"
                      disabled={mutating}
                      onClick={() =>
                        deleteHabit.mutate({ sessionId: session.id, habitId: h.id })
                      }
                    >
                      ×
                    </button>
                  </div>
                ))
              )}

              <form className="add-row" onSubmit={submitExtra}>
                <input
                  type="text"
                  value={extraInput}
                  placeholder="Ej: Paré a tiempo cuando noté tilt…"
                  onChange={(e) => setExtraInput(e.target.value)}
                  aria-label="Añadir nota extra"
                />
                <button className="btn btn-sm btn-p" type="submit" disabled={addExtra.isPending}>
                  +
                </button>
              </form>
            </div>
          </div>

          <div className="card">
            <div className="card-head">
              <div className="card-head-icon">💭</div>
              <h2>Reflexión</h2>
            </div>
            <div>
              <RatingRow
                label="Calidad de la sesión (decisiones, no resultados)"
                value={form.rating}
                onSelect={(n) => setForm((f) => ({ ...f, rating: n }))}
              />
              <RatingRow
                label="Nivel de energía al terminar"
                value={form.energy}
                onSelect={(n) => setForm((f) => ({ ...f, energy: n }))}
              />
              <CoolField
                label="¿Qué ha ido bien?"
                value={form.bien}
                placeholder="Ej: Mantuve la calma tras bad beat, buen fold en el river…"
                onChange={(v) => setForm((f) => ({ ...f, bien: v }))}
              />
              <CoolField
                label="¿Qué error he cometido? (sin excusas)"
                value={form.error}
                placeholder="Ej: Jugué 20 min extra con tilt…"
                onChange={(v) => setForm((f) => ({ ...f, error: v }))}
              />
              <CoolField
                label="¿Qué haré diferente mañana?"
                value={form.manana}
                placeholder="Ej: Parar si pierdo 2 buy-ins…"
                onChange={(v) => setForm((f) => ({ ...f, manana: v }))}
              />
            </div>
          </div>

          <div className="btn-row">
            <button
              className="btn btn-p"
              disabled={saveCooldown.isPending}
              onClick={() => saveCooldown.mutate({ sessionId: session.id, cooldown: form })}
            >
              💾 {session.cool_saved ? 'Cooldown guardado ✓' : 'Guardar cooldown'}
            </button>
          </div>
        </>
      )}
    </div>
  )
}

function RatingRow({
  label,
  value,
  onSelect,
}: {
  label: string
  value: number | null
  onSelect: (n: number) => void
}) {
  return (
    <div className="cool-field">
      <label>{label}</label>
      <div className="rating-row">
        {RATINGS.map((n) => (
          <button
            key={n}
            type="button"
            className={`rbtn ${value === n ? 'sel' : ''}`}
            onClick={() => onSelect(n)}
          >
            {n}
          </button>
        ))}
      </div>
    </div>
  )
}

function CoolField({
  label,
  value,
  placeholder,
  onChange,
}: {
  label: string
  value: string
  placeholder: string
  onChange: (v: string) => void
}) {
  return (
    <div className="cool-field">
      <label>{label}</label>
      <textarea
        rows={2}
        value={value}
        placeholder={placeholder}
        onChange={(e) => onChange(e.target.value)}
      />
    </div>
  )
}
