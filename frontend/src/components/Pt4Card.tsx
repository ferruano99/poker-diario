import { useEffect, useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { ApiError, api, type Pt4Day } from '../lib/api'
import { dateStr, fmtDay } from '../lib/dates'
import { buildWeek, fmtManos } from '../lib/pt4'

// Calcomanía del bloque PT4 + horas de estudio del Dashboard legacy (renderDash):
// números del día, mini-gráfico de 7 días, importación del CSV y horas de estudio.
export default function Pt4Card() {
  const queryClient = useQueryClient()
  const today = dateStr(0)
  const from = dateStr(-6)

  const pt4Query = useQuery({
    queryKey: ['pt4', from, today],
    queryFn: () => api.listPt4(from, today),
  })
  const estudioQuery = useQuery({
    queryKey: ['estudio-horas', today],
    queryFn: () => api.getEstudioHoras(today),
  })

  const rows = pt4Query.data ?? []
  const week = buildWeek(rows)
  const todayRow: Pt4Day | undefined = rows.find((r) => r.fecha === today)

  const fileRef = useRef<HTMLInputElement>(null)
  const [importError, setImportError] = useState<string | null>(null)

  const importMut = useMutation({
    mutationFn: (content: string) => api.importPt4(content),
    onSuccess: () => {
      if (fileRef.current) fileRef.current.value = ''
      queryClient.invalidateQueries({ queryKey: ['pt4'] })
    },
  })
  const deleteMut = useMutation({
    mutationFn: (fecha: string) => api.deletePt4Day(fecha),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['pt4'] }),
  })

  async function onImport(): Promise<void> {
    setImportError(null)
    const file = fileRef.current?.files?.[0]
    if (!file) {
      setImportError('Selecciona un archivo CSV')
      return
    }
    importMut.mutate(await file.text())
  }

  // ── Horas de estudio: editable en local, se rehidrata cuando llega la query ──
  const [estudio, setEstudio] = useState('')
  useEffect(() => {
    if (estudioQuery.data) setEstudio(estudioQuery.data.horas?.toString() ?? '')
  }, [estudioQuery.data])

  const saveEstudio = useMutation({
    mutationFn: (horas: number | null) => api.putEstudioHoras(today, horas),
    onSuccess: (data) => {
      queryClient.setQueryData(['estudio-horas', today], data)
    },
  })

  function onSaveEstudio(): void {
    const val = parseFloat(estudio)
    saveEstudio.mutate(estudio.trim() === '' || isNaN(val) || val < 0 ? null : val)
  }

  const maxHoras = Math.max(...week.map((b) => b.horas), 0.1)
  const hasAny = week.some((b) => b.horas > 0)

  return (
    <div className="card pt4-card">
      <div className="card-head">
        <div className="card-head-icon">🃏</div>
        <h2>Volumen jugado</h2>
      </div>

      {/* Números del día */}
      {todayRow ? (
        <div className="pt4-today">
          <div>
            <div className="pt4-num">
              {todayRow.horas.toFixed(2)}
              <span className="pt4-unit">h</span>
            </div>
            <div className="pt4-num-label">horas jugadas</div>
          </div>
          <div className="pt4-divider" />
          <div>
            <div className="pt4-num">{todayRow.manos.toLocaleString('es-ES')}</div>
            <div className="pt4-num-label">manos</div>
          </div>
          <button
            className="pt4-del"
            title="Borrar datos de hoy"
            disabled={deleteMut.isPending}
            onClick={() => {
              if (window.confirm(`¿Eliminar datos PT4 de ${fmtDay(today)}?`)) {
                deleteMut.mutate(today)
              }
            }}
          >
            ×
          </button>
        </div>
      ) : (
        <div className="pt4-empty">Sin datos de hoy — importa el report</div>
      )}

      {/* Mini-gráfico últimos 7 días */}
      <div className="pt4-chart-label">Últimos 7 días · horas / manos</div>
      {hasAny ? (
        <svg
          className="pt4-chart"
          viewBox="0 0 214 88"
          xmlns="http://www.w3.org/2000/svg"
        >
          {week.map((b, i) => {
            const x = i * 30 + 4
            const barH = Math.round((b.horas / maxHoras) * 42)
            const barY = 58 - barH
            const col = b.isToday ? '#6366f1' : b.horas > 0 ? '#a5b4fc' : '#f3f4f6'
            return (
              <g key={b.fecha}>
                <rect x={x} y={barY} width={22} height={barH || 2} rx={3} fill={col} />
                {b.horas > 0 && (
                  <text
                    x={x + 11}
                    y={barY - 3}
                    textAnchor="middle"
                    fontSize={7.5}
                    fill={b.isToday ? '#6366f1' : '#9ca3af'}
                  >
                    {b.horas.toFixed(1)}
                  </text>
                )}
                <text
                  x={x + 11}
                  y={68}
                  textAnchor="middle"
                  fontSize={9}
                  fontWeight={b.isToday ? 700 : 400}
                  fill={b.isToday ? '#6366f1' : '#9ca3af'}
                >
                  {b.label}
                </text>
                {b.manos > 0 && (
                  <text
                    x={x + 11}
                    y={79}
                    textAnchor="middle"
                    fontSize={8}
                    fill={b.isToday ? '#818cf8' : '#c4b5fd'}
                  >
                    {fmtManos(b.manos)}
                  </text>
                )}
              </g>
            )
          })}
        </svg>
      ) : (
        <div className="pt4-empty">Sin datos recientes</div>
      )}

      {/* Importar CSV */}
      <div className="pt4-section-label">{todayRow ? 'Actualizar' : 'Importar'}</div>
      <div className="pt4-import">
        <input ref={fileRef} type="file" accept=".csv" className="pt4-file" />
        <button
          className="btn btn-sm btn-g"
          disabled={importMut.isPending}
          onClick={onImport}
        >
          Importar
        </button>
      </div>
      {importError && (
        <p className="alert" role="alert">
          {importError}
        </p>
      )}
      {importMut.isError && (
        <p className="alert" role="alert">
          {importMut.error instanceof ApiError
            ? importMut.error.message
            : 'No se pudo importar el CSV'}
        </p>
      )}
      {importMut.isSuccess && (
        <p className="pt4-ok">PT4 importado: {importMut.data.imported_days} día(s) ✓</p>
      )}

      {/* Horas de estudio */}
      <div className="pt4-estudio">
        <div className="pt4-section-label">📚 Horas de estudio</div>
        <div className="pt4-estudio-row">
          <input
            type="number"
            min={0}
            step={0.25}
            placeholder="0"
            value={estudio}
            onChange={(e) => setEstudio(e.target.value)}
            className="pt4-estudio-inp"
            aria-label="Horas de estudio de hoy"
          />
          <span className="pt4-estudio-hint">horas estudiadas hoy</span>
          <button
            className="btn btn-sm btn-p"
            disabled={saveEstudio.isPending}
            onClick={onSaveEstudio}
          >
            Guardar
          </button>
        </div>
      </div>
    </div>
  )
}
