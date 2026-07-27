import { useEffect, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import MonthReviewModal from '../components/MonthReviewModal'
import { ApiError, api, type MonthData, type MonthItem, type MonthReview } from '../lib/api'
import {
  capitalize,
  fmtMonth,
  isMonthOver,
  monthRange,
  monthStr,
  pct,
  pctColor,
} from '../lib/months'

const EMPTY: MonthData = {
  hvol: null,
  hest: null,
  hvol_real: null,
  hest_real: null,
  manos_obj: null,
  topics: [],
  rutina: [],
  saved: false,
  revisiones: [],
}

/** '' ↔ null: los inputs numéricos se editan como texto y se guardan como número. */
function toNum(s: string): number | null {
  const v = parseFloat(s)
  return s.trim() === '' || isNaN(v) ? null : v
}

export default function MesPage() {
  const queryClient = useQueryClient()
  const [offset, setOffset] = useState(0)
  const mes = monthStr(offset)
  const { from, to } = monthRange(mes)

  const monthQuery = useQuery({
    queryKey: ['month', mes],
    queryFn: () => api.getMonth(mes),
  })
  const pt4Query = useQuery({
    queryKey: ['pt4', from, to],
    queryFn: () => api.listPt4(from, to),
  })
  const estudioQuery = useQuery({
    queryKey: ['estudio-horas', from, to],
    queryFn: () => api.listEstudioHoras(from, to),
  })

  // Borrador local: la vista se edita en local y se persiste al pulsar Guardar
  // (los ticks de topics/rutina sí guardan al momento, como el legacy).
  const [draft, setDraft] = useState<MonthData>(EMPTY)
  const [topicInput, setTopicInput] = useState('')
  const [rutinaInput, setRutinaInput] = useState('')
  const [reviewOpen, setReviewOpen] = useState(false)
  const [toast, setToast] = useState<string | null>(null)

  useEffect(() => {
    if (monthQuery.data) setDraft(monthQuery.data.datos)
  }, [monthQuery.data])

  const saveMut = useMutation({
    mutationFn: (datos: MonthData) => api.putMonth(mes, datos),
    onSuccess: (data) => {
      queryClient.setQueryData(['month', mes], data)
      void queryClient.invalidateQueries({ queryKey: ['months'] })
    },
  })

  function persist(datos: MonthData, msg?: string): void {
    setDraft(datos)
    saveMut.mutate(datos, {
      onSuccess: () => {
        if (msg) {
          setToast(msg)
          setTimeout(() => setToast(null), 2000)
        }
      },
    })
  }

  // ── Acumulado del mes: PT4 (horas/manos) y horas de estudio ──
  const pt4Rows = pt4Query.data ?? []
  const estudioRows = estudioQuery.data ?? []
  const pt4Horas = pt4Rows.reduce((s, r) => s + r.horas, 0)
  const pt4Manos = pt4Rows.reduce((s, r) => s + r.manos, 0)
  const estudioHoras = estudioRows.reduce((s, r) => s + (r.horas ?? 0), 0)
  const hayAcumulado = pt4Rows.length > 0 || estudioRows.length > 0

  const pctVol = pct(pt4Horas, draft.hvol)
  const pctEst = pct(estudioHoras, draft.hest)
  const pctManos = pct(pt4Manos, draft.manos_obj)

  // ── Banner de revisión: mes terminado, guardado y sin revisar ──
  const showReviewBanner =
    isMonthOver(mes) && draft.saved && draft.revisiones.length === 0

  function toggleItem(key: 'topics' | 'rutina', i: number): void {
    const items = draft[key].map((it, j) => (j === i ? { ...it, done: !it.done } : it))
    persist({ ...draft, [key]: items })
  }

  function delItem(key: 'topics' | 'rutina', i: number): void {
    persist({ ...draft, [key]: draft[key].filter((_, j) => j !== i) })
  }

  function addItem(key: 'topics' | 'rutina', texto: string): void {
    const t = texto.trim()
    if (!t) return
    const item: MonthItem = { texto: t, done: false }
    persist({ ...draft, [key]: [...draft[key], item] })
  }

  function saveReview(review: MonthReview): void {
    persist(
      { ...draft, saved: true, revisiones: [...draft.revisiones, review] },
      'Revisión guardada ✓',
    )
    setReviewOpen(false)
  }

  return (
    <div>
      {showReviewBanner && (
        <div className="review-banner">
          <div className="ri">⏰</div>
          <div style={{ flex: 1 }}>
            <h3>El mes de {fmtMonth(mes)} ha terminado — toca revisión</h3>
            <p>¿Cumpliste los objetivos? Anota puntos positivos, negativos y qué ajustas.</p>
          </div>
          <button
            className="btn btn-sm"
            style={{ background: '#f59e0b', flexShrink: 0 }}
            onClick={() => setReviewOpen(true)}
          >
            Revisar
          </button>
        </div>
      )}

      <div className="month-nav">
        <button onClick={() => setOffset((o) => o - 1)} aria-label="Mes anterior">
          ‹
        </button>
        <div className="mlabel">{capitalize(fmtMonth(mes))}</div>
        <button className="today-btn" onClick={() => setOffset(0)}>
          Este mes
        </button>
        <button onClick={() => setOffset((o) => o + 1)} aria-label="Mes siguiente">
          ›
        </button>
      </div>

      <div className="def-box obj">
        <span>🎯</span>
        <span>
          <strong>Objetivos de mes</strong> — solo lo que depende de ti: horas de volumen,
          horas de estudio, topics, rutina. No resultados.
        </span>
      </div>

      {monthQuery.error && (
        <p className="alert" role="alert">
          {monthQuery.error instanceof ApiError
            ? monthQuery.error.message
            : 'No se pudo cargar el mes'}
        </p>
      )}

      <div className="card">
        <div className="card-head">
          <div className="card-head-icon">📊</div>
          <h2>Volumen y estudio</h2>
        </div>
        <div className="card-body">
          {hayAcumulado && (
            <div className="month-acc">
              <div className="month-acc-title">
                📊 Acumulado este mes
                {pt4Rows.length > 0 &&
                  ` · PT4 ${pt4Rows.length} día${pt4Rows.length !== 1 ? 's' : ''}`}
              </div>
              <div className="month-acc-row">
                {pt4Rows.length > 0 && (
                  <>
                    <div className="month-acc-cell">
                      <div className="month-acc-num">
                        {pt4Horas.toFixed(1)}
                        <span className="month-acc-unit">h</span>
                      </div>
                      <div className="month-acc-label">horas jugadas</div>
                      {pctVol !== null && (
                        <div className="month-acc-pct" style={{ color: pctColor(pctVol) }}>
                          {pctVol}%
                        </div>
                      )}
                    </div>
                    <div className="month-acc-sep" />
                    <div className="month-acc-cell">
                      <div className="month-acc-num">{pt4Manos.toLocaleString('es-ES')}</div>
                      <div className="month-acc-label">manos</div>
                      {pctManos !== null && draft.manos_obj !== null && (
                        <div className="month-acc-pct" style={{ color: pctColor(pctManos) }}>
                          {pctManos}% de {draft.manos_obj.toLocaleString('es-ES')}
                        </div>
                      )}
                    </div>
                  </>
                )}
                {estudioRows.length > 0 && (
                  <>
                    {pt4Rows.length > 0 && <div className="month-acc-sep" />}
                    <div className="month-acc-cell">
                      <div className="month-acc-num" style={{ color: '#059669' }}>
                        {estudioHoras.toFixed(1)}
                        <span className="month-acc-unit">h</span>
                      </div>
                      <div className="month-acc-label">estudio</div>
                      {pctEst !== null && (
                        <div
                          className="month-acc-pct"
                          style={{ color: pctColor(pctEst, '#059669') }}
                        >
                          {pctEst}%
                        </div>
                      )}
                    </div>
                  </>
                )}
              </div>
            </div>
          )}

          <div className="month-nums">
            <NumField
              id="mes-hvol"
              label="Horas de volumen (objetivo)"
              value={draft.hvol}
              placeholder="Ej: 60"
              onChange={(v) => setDraft({ ...draft, hvol: v })}
            />
            <NumField
              id="mes-hest"
              label="Horas de estudio (objetivo)"
              value={draft.hest}
              placeholder="Ej: 8"
              onChange={(v) => setDraft({ ...draft, hest: v })}
            />
            <NumField
              id="mes-manos-obj"
              label="Manos al mes (objetivo)"
              value={draft.manos_obj}
              placeholder="Ej: 30000"
              onChange={(v) => setDraft({ ...draft, manos_obj: v })}
            />
            <NumField
              id="mes-hvol-real"
              label="Horas de volumen (real)"
              value={draft.hvol_real}
              placeholder="0"
              onChange={(v) => setDraft({ ...draft, hvol_real: v })}
            />
            <NumField
              id="mes-hest-real"
              label="Horas de estudio (real)"
              value={draft.hest_real}
              placeholder="0"
              onChange={(v) => setDraft({ ...draft, hest_real: v })}
            />
          </div>
        </div>
      </div>

      <ItemsCard
        icon="🔬"
        title="Topics a trabajar este mes"
        items={draft.topics}
        emptyText="Sin topics — añade lo que quieres estudiar este mes"
        placeholder="Ej: 3-bet pots en posición, turn sizing en boards secos..."
        input={topicInput}
        setInput={setTopicInput}
        onAdd={() => {
          addItem('topics', topicInput)
          setTopicInput('')
        }}
        onToggle={(i) => toggleItem('topics', i)}
        onDel={(i) => delItem('topics', i)}
      />

      <ItemsCard
        icon="🧠"
        title="Objetivos de rutina / concentración"
        items={draft.rutina}
        emptyText="Sin objetivos de rutina"
        placeholder="Ej: Warmup antes de cada sesión, parar si tilt en 15 min..."
        input={rutinaInput}
        setInput={setRutinaInput}
        onAdd={() => {
          addItem('rutina', rutinaInput)
          setRutinaInput('')
        }}
        onToggle={(i) => toggleItem('rutina', i)}
        onDel={(i) => delItem('rutina', i)}
      />

      <div className="btn-row" style={{ display: 'flex', gap: 8 }}>
        <button
          className="btn btn-p"
          disabled={saveMut.isPending}
          onClick={() => persist({ ...draft, saved: true }, 'Mes guardado ✓')}
        >
          💾 Guardar mes
        </button>
        <button className="btn btn-ghost" onClick={() => setReviewOpen(true)}>
          📋 Hacer revisión del mes
        </button>
      </div>

      {saveMut.isError && (
        <p className="alert" role="alert">
          {saveMut.error instanceof ApiError
            ? saveMut.error.message
            : 'No se pudo guardar el mes'}
        </p>
      )}
      {toast && <div className="toast show">{toast}</div>}

      {reviewOpen && (
        <MonthReviewModal
          mes={mes}
          datos={draft}
          onSave={saveReview}
          onClose={() => setReviewOpen(false)}
        />
      )}
    </div>
  )
}

function NumField({
  id,
  label,
  value,
  placeholder,
  onChange,
}: {
  id: string
  label: string
  value: number | null
  placeholder: string
  onChange: (v: number | null) => void
}) {
  // label e input son hermanos (no anidados): `.num-field` los apila en columna.
  return (
    <div className="num-field">
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        type="number"
        min={0}
        placeholder={placeholder}
        value={value ?? ''}
        onChange={(e) => onChange(toNum(e.target.value))}
      />
    </div>
  )
}

function ItemsCard({
  icon,
  title,
  items,
  emptyText,
  placeholder,
  input,
  setInput,
  onAdd,
  onToggle,
  onDel,
}: {
  icon: string
  title: string
  items: MonthItem[]
  emptyText: string
  placeholder: string
  input: string
  setInput: (v: string) => void
  onAdd: () => void
  onToggle: (i: number) => void
  onDel: (i: number) => void
}) {
  return (
    <div className="card">
      <div className="card-head">
        <div className="card-head-icon">{icon}</div>
        <h2>{title}</h2>
      </div>
      <div className="card-body">
        {items.length === 0 ? (
          <div className="empty">{emptyText}</div>
        ) : (
          items.map((it, i) => (
            <div key={i} className={`habit-item ${it.done ? 'done' : ''}`}>
              <input
                type="checkbox"
                checked={it.done}
                onChange={() => onToggle(i)}
                aria-label={it.texto}
              />
              <span className="hl">{it.texto}</span>
              <span className="del" onClick={() => onDel(i)} role="button" title="Borrar">
                ×
              </span>
            </div>
          ))
        )}
        <div className="add-row">
          <input
            type="text"
            placeholder={placeholder}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') onAdd()
            }}
            aria-label={title}
          />
          <button className="btn btn-sm btn-p" onClick={onAdd}>
            +
          </button>
        </div>
      </div>
    </div>
  )
}
