import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'

import RatingStars from '../components/RatingStars'
import {
  ApiError,
  api,
  type DirectionSnapshot,
  type HistoryDay,
  type MonthData,
  type MonthOut,
  type SessionOut,
} from '../lib/api'
import { fmtDay } from '../lib/dates'
import { avgRating, habitStats, savedSessions } from '../lib/history'
import { capitalize, fmtMonth, pct, pctBadgeClass, pctColor } from '../lib/months'

type Tab = 'meses' | 'dias' | 'dir'

export default function HistorialPage() {
  const [tab, setTab] = useState<Tab>('meses')

  return (
    <div>
      <div className="hist-tabs">
        <button
          className={`btn btn-sm ${tab === 'meses' ? 'btn-p' : 'btn-ghost'}`}
          onClick={() => setTab('meses')}
        >
          📅 Meses
        </button>
        <button
          className={`btn btn-sm ${tab === 'dias' ? 'btn-p' : 'btn-ghost'}`}
          onClick={() => setTab('dias')}
        >
          🗓 Días
        </button>
        <button
          className={`btn btn-sm ${tab === 'dir' ? 'btn-p' : 'btn-ghost'}`}
          onClick={() => setTab('dir')}
        >
          🧭 Dirección
        </button>
      </div>

      {tab === 'meses' && <HistMeses />}
      {tab === 'dias' && <HistDias />}
      {tab === 'dir' && <HistDireccion />}
    </div>
  )
}

// ── Días ──
function HistDias() {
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
    <div className="card">
      <div className="card-head">
        <div className="card-head-icon">🗓</div>
        <h2>Sesiones diarias</h2>
      </div>
      <div className="card-body">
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

// ── Meses ──
function HistMeses() {
  const { data, isLoading, error } = useQuery({
    queryKey: ['months', 'saved'],
    queryFn: () => api.listMonths(true),
  })
  const [open, setOpen] = useState<Set<string>>(new Set())

  function toggle(mes: string): void {
    setOpen((prev) => {
      const next = new Set(prev)
      if (next.has(mes)) next.delete(mes)
      else next.add(mes)
      return next
    })
  }

  const months = data ?? []

  return (
    <div className="card">
      <div className="card-head">
        <div className="card-head-icon">📅</div>
        <h2>Objetivos por mes</h2>
      </div>
      <div className="card-body">
        {isLoading && <p>Cargando…</p>}
        {error && (
          <p className="alert" role="alert">
            {error instanceof ApiError ? error.message : 'No se pudieron cargar los meses'}
          </p>
        )}
        {!isLoading && months.length === 0 && (
          <div className="empty">Aún no hay meses guardados.</div>
        )}
        {months.map((m) => (
          <HistMesCard key={m.mes} month={m} isOpen={open.has(m.mes)} onToggle={() => toggle(m.mes)} />
        ))}
      </div>
    </div>
  )
}

function HistMesCard({
  month,
  isOpen,
  onToggle,
}: {
  month: MonthOut
  isOpen: boolean
  onToggle: () => void
}) {
  const d = month.datos
  const pctVol = d.hvol && d.hvol_real ? pct(d.hvol_real, d.hvol) : null
  const pctEst = d.hest && d.hest_real ? pct(d.hest_real, d.hest) : null
  const hasRevision = d.revisiones.length > 0
  const topicsDone = d.topics.filter((t) => t.done).length

  return (
    <div className="hist-mes-card">
      <div className="hist-mes-head" onClick={onToggle}>
        <div style={{ fontSize: 22 }}>📅</div>
        <div className="hm-title">{capitalize(fmtMonth(month.mes))}</div>
        <div className="hist-day-badges">
          {pctVol !== null && (
            <span className={`badge ${pctBadgeClass(pctVol)}`}>🃏 Vol {pctVol}%</span>
          )}
          {pctEst !== null && (
            <span className={`badge ${pctBadgeClass(pctEst)}`}>📚 Est {pctEst}%</span>
          )}
          {d.topics.length > 0 && (
            <span className="badge badge-blue">
              🔬 {topicsDone}/{d.topics.length}
            </span>
          )}
          <span className={`badge ${hasRevision ? 'badge-green' : 'badge-yellow'}`}>
            {hasRevision ? '✓ Revisado' : 'Sin revisar'}
          </span>
        </div>
        <div className="hist-day-chevron">{isOpen ? '⌄' : '›'}</div>
      </div>
      {isOpen && (
        <div className="hist-mes-body">
          <HistMesBody datos={d} />
        </div>
      )}
    </div>
  )
}

function HistMesBody({ datos }: { datos: MonthData }) {
  return (
    <>
      {(datos.hvol || datos.hest) && (
        <div style={{ marginBottom: 14 }}>
          {datos.hvol != null && (
            <ProgressRow label="🃏 Volumen" real={datos.hvol_real ?? 0} objetivo={datos.hvol} />
          )}
          {datos.hest != null && (
            <ProgressRow label="📚 Estudio" real={datos.hest_real ?? 0} objetivo={datos.hest} />
          )}
        </div>
      )}

      {datos.topics.length > 0 && (
        <>
          <div className="hist-text-label" style={{ marginBottom: 6 }}>
            🔬 Topics
          </div>
          <div className="hist-check-row">
            {datos.topics.map((t, i) => (
              <span key={i} className={`hist-check-item ${t.done ? 'ok' : 'nok'}`}>
                {t.done ? '✓' : '○'} {t.texto}
              </span>
            ))}
          </div>
        </>
      )}

      {datos.rutina.length > 0 && (
        <>
          <div className="hist-text-label" style={{ margin: '10px 0 6px' }}>
            🧠 Rutina
          </div>
          <div className="hist-check-row">
            {datos.rutina.map((r, i) => (
              <span key={i} className={`hist-check-item ${r.done ? 'ok' : 'nok'}`}>
                {r.done ? '✓' : '○'} {r.texto}
              </span>
            ))}
          </div>
        </>
      )}

      {datos.revisiones.map((rev, i) => (
        <div
          key={i}
          style={{ marginTop: 14, paddingTop: 12, borderTop: '1px solid var(--border)' }}
        >
          <div className="hist-text-label" style={{ marginBottom: 8 }}>
            📋 Revisión{datos.revisiones.length > 1 ? ` ${i + 1}` : ''} · {rev.fecha}
          </div>
          {rev.bien && (
            <div className="hist-text-block">
              <div className="hist-text-label">✅ Qué fue bien</div>
              {rev.bien}
            </div>
          )}
          {rev.fallo && (
            <div className="hist-text-block">
              <div className="hist-text-label">❌ Qué falló</div>
              {rev.fallo}
            </div>
          )}
          {rev.ajuste && (
            <div className="hist-text-block">
              <div className="hist-text-label">🔧 Ajuste</div>
              {rev.ajuste}
            </div>
          )}
          {rev.celebrar && (
            <div className="hist-text-block">
              <div className="hist-text-label">🎉 Celebrar</div>
              {rev.celebrar}
            </div>
          )}
        </div>
      ))}
    </>
  )
}

function ProgressRow({
  label,
  real,
  objetivo,
}: {
  label: string
  real: number
  objetivo: number
}) {
  const p = pct(real, objetivo) ?? 0
  return (
    <div className="prog-row">
      <div className="prog-label">{label}</div>
      <div className="prog-bar-wrap">
        <div className="prog-bar" style={{ width: `${p}%`, background: pctColor(p) }} />
      </div>
      <div className="prog-val" style={{ color: pctColor(p) }}>
        {real}h<span style={{ color: '#9ca3af', fontSize: 10 }}>/{objetivo}h</span>
      </div>
    </div>
  )
}

// ── Dirección ──
function HistDireccion() {
  const { data, isLoading, error } = useQuery({
    queryKey: ['direction-snapshots'],
    queryFn: () => api.listDirectionSnapshots(),
  })

  const snaps = data ?? []

  return (
    <div className="card">
      <div className="card-head">
        <div className="card-head-icon">🧭</div>
        <h2>Historial de dirección</h2>
      </div>
      <div className="card-body">
        {isLoading && <p>Cargando…</p>}
        {error && (
          <p className="alert" role="alert">
            {error instanceof ApiError ? error.message : 'No se pudo cargar el historial'}
          </p>
        )}
        {!isLoading && snaps.length === 0 && (
          <div className="empty">
            Sin snapshots aún. Ve a "Mi dirección" y pulsa Guardar.
          </div>
        )}
        {snaps.map((s, i) => (
          <DirSnapshotCard key={i} snapshot={s} />
        ))}
      </div>
    </div>
  )
}

function DirSnapshotCard({ snapshot }: { snapshot: DirectionSnapshot }) {
  const fecha = new Date(snapshot.fecha + 'T12:00:00').toLocaleDateString('es-ES', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  })
  return (
    <div className="dir-snapshot">
      <div className="ds-date">📅 {fecha}</div>
      {snapshot.items.map((item, i) => (
        <div key={i}>
          <div className="ds-dir">🧭 {item.texto}</div>
          {item.porque && <div className="ds-why">{item.porque}</div>}
        </div>
      ))}
      {snapshot.porque && <div className="ds-rec">💡 "{snapshot.porque}"</div>}
    </div>
  )
}
