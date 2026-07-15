import type { Pt4Day } from './api'
import { dateStr } from './dates'

// D L M X J V S, indexado por getDay() (0=domingo), igual que el legacy.
const DOW = ['D', 'L', 'M', 'X', 'J', 'V', 'S']

export interface WeekBar {
  fecha: string
  label: string
  horas: number
  manos: number
  isToday: boolean
}

// Últimos 7 días terminando hoy, con horas/manos de cada uno (0 si no hay dato).
export function buildWeek(rows: Pt4Day[]): WeekBar[] {
  const byFecha = new Map(rows.map((r) => [r.fecha, r]))
  const bars: WeekBar[] = []
  for (let i = 6; i >= 0; i--) {
    const fecha = dateStr(-i)
    const d = new Date(fecha + 'T12:00:00')
    const row = byFecha.get(fecha)
    bars.push({
      fecha,
      label: DOW[d.getDay()],
      horas: row?.horas ?? 0,
      manos: row?.manos ?? 0,
      isToday: i === 0,
    })
  }
  return bars
}

// 1234 -> "1.2k" ; 950 -> "950" (igual que fmtManos del legacy).
export function fmtManos(m: number): string {
  return m >= 1000 ? (m / 1000).toFixed(1).replace(/\.0$/, '') + 'k' : String(m)
}
