import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'

import { api } from '../lib/api'
import { capitalize, fmtMonth, monthRange, monthStr } from '../lib/months'

/** Mes que toca revisar, o null si hoy no es momento de avisar.
 *
 * Réplica de checkMonthEndAlert: solo el último día del mes (se revisa el mes
 * que acaba) o los tres primeros (se revisa el anterior).
 */
function monthToCheck(today: Date): string | null {
  const tomorrow = new Date(today)
  tomorrow.setDate(today.getDate() + 1)
  const isLastDay = tomorrow.getMonth() !== today.getMonth()
  const isFirstDays = today.getDate() <= 3

  if (isLastDay) return monthStr(0)
  if (isFirstDays) return monthStr(-1)
  return null
}

// Alerta de fin de mes del Dashboard legacy: verde si el objetivo de volumen
// está cumplido, azul (solo el último día) como aviso suave si no.
export default function MonthEndAlert() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  const today = new Date()
  const mes = monthToCheck(today)
  const isLastDay = mes === monthStr(0)

  const settingsQuery = useQuery({
    queryKey: ['settings'],
    queryFn: () => api.getSettings(),
  })
  const monthQuery = useQuery({
    queryKey: ['month', mes],
    queryFn: () => api.getMonth(mes as string),
    enabled: mes !== null,
  })
  const range = mes ? monthRange(mes) : null
  const pt4Query = useQuery({
    queryKey: ['pt4', range?.from, range?.to],
    queryFn: () => api.listPt4(range?.from, range?.to),
    enabled: mes !== null,
  })

  const dismissMut = useMutation({
    mutationFn: (m: string) =>
      api.putSettings({
        dismissed_month_alerts: [...(settingsQuery.data?.dismissed_month_alerts ?? []), m],
      }),
    onSuccess: (data) => queryClient.setQueryData(['settings'], data),
  })

  if (mes === null) return null

  const dismissed = settingsQuery.data?.dismissed_month_alerts ?? []
  if (dismissed.includes(mes)) return null

  const datos = monthQuery.data?.datos
  if (!datos) return null
  // Si ya hay revisión, no hay nada que recordar.
  if (datos.revisiones.length > 0) return null

  const horas = (pt4Query.data ?? []).reduce((s, r) => s + r.horas, 0)
  const hvol = datos.hvol ?? 0
  const objetivoCumplido = hvol > 0 && horas >= hvol

  // Fuera del último día solo avisamos si hay algo que celebrar.
  if (!objetivoCumplido && !isLastDay) return null

  const label = capitalize(fmtMonth(mes))

  if (objetivoCumplido) {
    return (
      <div className="month-alert ok">
        <div className="ma-icon">🎉</div>
        <div className="ma-body">
          <div className="ma-title">¡Objetivo de {label} conseguido!</div>
          <div className="ma-sub">
            {horas.toFixed(1)}h jugadas de {hvol}h objetivo. Es momento de hacer la revisión
            del mes.
          </div>
        </div>
        <div className="ma-actions">
          <button
            className="btn btn-sm"
            style={{ background: '#10b981' }}
            onClick={() => {
              dismissMut.mutate(mes)
              navigate('/mes')
            }}
          >
            Hacer revisión
          </button>
          <button className="btn btn-sm btn-g" onClick={() => dismissMut.mutate(mes)}>
            ✕
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="month-alert info">
      <div className="ma-icon">📅</div>
      <div className="ma-body">
        <div className="ma-title">Fin de mes — {label}</div>
        <div className="ma-sub">
          {hvol === 0
            ? 'Hoy termina el mes. Puedes configurar objetivos en Objetivos del mes.'
            : `Hoy termina el mes. Llevas ${horas.toFixed(1)}h de ${hvol}h objetivo.`}
        </div>
      </div>
      <div className="ma-actions">
        <button className="btn btn-sm btn-g" onClick={() => dismissMut.mutate(mes)}>
          ✕
        </button>
      </div>
    </div>
  )
}
