import { useQuery } from '@tanstack/react-query'

import { useAuth } from '../auth/AuthContext'
import FraseBanner from '../components/FraseBanner'
import MejorasCard from '../components/MejorasCard'
import MonthEndAlert from '../components/MonthEndAlert'
import Pt4Card from '../components/Pt4Card'
import { ApiError, api, type HistoryDay } from '../lib/api'
import { dateStr } from '../lib/dates'
import { avgRating, habitStats } from '../lib/history'

const WEEK_OFFSETS = [-6, -5, -4, -3, -2, -1, 0]

function shortDayLabel(fecha: string): string {
  const d = new Date(fecha + 'T12:00:00')
  return d.toLocaleDateString('es-ES', { weekday: 'short' }).replace('.', '')
}

export default function DashboardPage() {
  const { user } = useAuth()
  const from = dateStr(-6)
  const to = dateStr(0)

  const { data, isLoading, error } = useQuery({
    queryKey: ['history', from, to],
    queryFn: () => api.getHistory(from, to),
  })

  const byFecha = new Map<string, HistoryDay>((data ?? []).map((d) => [d.fecha, d]))

  return (
    <div>
      {(user?.streak ?? 0) >= 2 && (
        <div className="streak-banner">
          <div className="si">🔥</div>
          <div className="st">{user?.streak} días seguidos</div>
        </div>
      )}

      <MonthEndAlert />

      <FraseBanner />

      <div className="card">
        <div className="card-head">
          <div className="card-head-icon">📆</div>
          <h2>Últimos 7 días</h2>
        </div>

        {isLoading && <p>Cargando…</p>}
        {error && (
          <p className="alert" role="alert">
            {error instanceof ApiError ? error.message : 'No se pudo cargar el resumen'}
          </p>
        )}

        {!isLoading && (
          <div className="week-strip">
            {WEEK_OFFSETS.map((offset) => {
              const fecha = dateStr(offset)
              const day = byFecha.get(fecha)
              const { done, total } = day ? habitStats(day.sessions) : { done: 0, total: 0 }
              const rating = day ? avgRating(day.sessions) : null
              return (
                <div key={fecha} className={`week-day ${offset === 0 ? 'today' : ''}`}>
                  <div className="week-day-label">{shortDayLabel(fecha)}</div>
                  {total > 0 ? (
                    <div className="week-day-stat">
                      {done}/{total}
                    </div>
                  ) : (
                    <div className="week-day-stat muted">—</div>
                  )}
                  {rating !== null && <div className="week-day-rating">⭐ {rating.toFixed(1)}</div>}
                </div>
              )
            })}
          </div>
        )}
      </div>

      <div className="two-col" style={{ marginTop: 14 }}>
        <Pt4Card />
        <MejorasCard />
      </div>
    </div>
  )
}
