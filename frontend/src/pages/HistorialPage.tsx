import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'

import RatingStars from '../components/RatingStars'
import { ApiError, api, type HistoryDay, type SessionOut } from '../lib/api'
import { fmtDay } from '../lib/dates'
import { avgRating, habitStats, savedSessions } from '../lib/history'

function pctBadgeClass(pct: number): string {
  return pct >= 80 ? 'badge-green' : pct >= 50 ? 'badge-yellow' : 'badge-red'
}

export default function HistorialPage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ['history'],
    queryFn: () => api.getHistory(),
  })
  const [open, setOpen] = useState<Set<string>>(new Set())

  function toggle(fecha: string): void {
    setOpen((prev) => {
      const next = new Set(prev)
      if (next.has(fecha)) next.delete(fecha)
      else next.add(fecha)
      return next
    })
  }

  const days = data ?? []

  return (
    <div>
      <div className="def-box">
        <span>📋</span>
        <span>Historial de días con warmup o cooldown guardados.</span>
      </div>

      {isLoading && <p>Cargando…</p>}
      {error && (
        <p className="alert" role="alert">
          {error instanceof ApiError ? error.message : 'No se pudo cargar el historial'}
        </p>
      )}

      {!isLoading && days.length === 0 && (
        <div className="empty">Aún no hay sesiones diarias guardadas.</div>
      )}

      {days.map((day) => (
        <HistDayCard
          key={day.fecha}
          day={day}
          isOpen={open.has(day.fecha)}
          onToggle={() => toggle(day.fecha)}
        />
      ))}
    </div>
  )
}

function HistDayCard({
  day,
  isOpen,
  onToggle,
}: {
  day: HistoryDay
  isOpen: boolean
  onToggle: () => void
}) {
  const saved = savedSessions(day.sessions)
  const { done, total } = habitStats(day.sessions)
  const rating = avgRating(day.sessions)

  return (
    <div className="hist-day-card">
      <div className="hist-day-head" onClick={onToggle}>
        <div className="hist-day-icon">🗓</div>
        <div className="hist-day-date">
          <div className="hdd-label">{fmtDay(day.fecha)}</div>
          <div className="hdd-sub">{saved.length > 1 ? `${saved.length} sesiones` : '1 sesión'}</div>
        </div>
        <div className="hist-day-badges">
          {total > 0 && (
            <span className={`badge ${pctBadgeClass(Math.round((done / total) * 100))}`}>
              {done}/{total} hábitos
            </span>
          )}
          {rating !== null && <span className="badge badge-purple">⭐ {rating.toFixed(1)}/10</span>}
        </div>
        <div className="hist-day-chevron">{isOpen ? '⌄' : '›'}</div>
      </div>
      {isOpen && (
        <div className="hist-day-body">
          {saved.length === 0 ? (
            <p className="empty">Sin datos guardados.</p>
          ) : (
            saved.map((session, i) => (
              <HistSessionBlock key={session.id} session={session} showTitle={saved.length > 1} idx={i} />
            ))
          )}
        </div>
      )}
    </div>
  )
}

function HistSessionBlock({
  session,
  showTitle,
  idx,
}: {
  session: SessionOut
  showTitle: boolean
  idx: number
}) {
  const habits = session.habits.filter((h) => h.tipo !== 'cool_extra')
  const cooldown = session.cooldown

  return (
    <div className="hist-sess-block">
      {showTitle && <div className="hist-sess-title">Sesión {idx + 1}</div>}

      {habits.length > 0 && (
        <div className="hist-check-row">
          {habits.map((h) => (
            <span key={h.id} className={`hist-check-item ${h.done ? 'ok' : 'nok'}`}>
              {h.done ? '✓' : '○'} {h.texto}
            </span>
          ))}
        </div>
      )}

      {(cooldown?.rating || cooldown?.energy) && (
        <div className="hist-ratings-row">
          {cooldown.rating != null && (
            <div>
              <div className="hist-rating-label">Calidad sesión</div>
              <RatingStars value={cooldown.rating} />
            </div>
          )}
          {cooldown.energy != null && (
            <div>
              <div className="hist-rating-label">Energía</div>
              <RatingStars value={cooldown.energy} />
            </div>
          )}
        </div>
      )}

      {cooldown?.bien && (
        <div className="hist-text-block">
          <div className="hist-text-label">✅ Qué fue bien</div>
          {cooldown.bien}
        </div>
      )}
      {cooldown?.error && (
        <div className="hist-text-block">
          <div className="hist-text-label">❌ Error</div>
          {cooldown.error}
        </div>
      )}
      {cooldown?.manana && (
        <div className="hist-text-block">
          <div className="hist-text-label">🔧 Mañana</div>
          {cooldown.manana}
        </div>
      )}
    </div>
  )
}
