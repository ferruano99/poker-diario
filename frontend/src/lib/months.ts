// Helpers de mes (clave 'YYYY-MM'), portados de las funciones monthStr/fmtMonth
// del legacy.

/** Clave 'YYYY-MM' desplazada `offset` meses desde el mes actual.
 *
 * Aritmética sobre año/mes en vez del `setMonth(getMonth()+off)` del legacy:
 * ese desborda el día 31 (31 de julio menos un mes → "31 de junio" → 1 de
 * julio), con lo que navegar hacia atrás desde un mes de 31 días se saltaba un
 * mes. Aquí el día no interviene.
 */
export function monthStr(offset: number): string {
  const now = new Date()
  const total = now.getFullYear() * 12 + now.getMonth() + offset
  const y = Math.floor(total / 12)
  const m = (total % 12) + 1
  return `${y}-${String(m).padStart(2, '0')}`
}

/** 'julio de 2026' */
export function fmtMonth(str: string): string {
  const [y, m] = str.split('-').map(Number)
  return new Date(y, m - 1, 1).toLocaleDateString('es-ES', {
    month: 'long',
    year: 'numeric',
  })
}

export function capitalize(s: string): string {
  return s.charAt(0).toUpperCase() + s.slice(1)
}

/** Primer y último día del mes, en formato 'YYYY-MM-DD' (para rangos de API). */
export function monthRange(mes: string): { from: string; to: string } {
  const [y, m] = mes.split('-').map(Number)
  const lastDay = new Date(y, m, 0).getDate()
  return { from: `${mes}-01`, to: `${mes}-${String(lastDay).padStart(2, '0')}` }
}

/** % de progreso acotado a 100, o null si no hay objetivo (como el legacy). */
export function pct(real: number, objetivo: number | null): number | null {
  if (!objetivo) return null
  return Math.min(Math.round((real / objetivo) * 100), 100)
}

/** Colores de progreso del legacy: verde ≥80, ámbar ≥50, rojo por debajo. */
export function pctColor(p: number | null, fallback = '#6366f1'): string {
  if (p === null) return fallback
  return p >= 80 ? '#15803d' : p >= 50 ? '#b45309' : '#b91c1c'
}

export function pctBadgeClass(p: number): string {
  return p >= 80 ? 'badge-green' : p >= 50 ? 'badge-yellow' : 'badge-red'
}

/** ¿Ya terminó este mes? Usado por el banner de revisión de la vista Mes. */
export function isMonthOver(mes: string): boolean {
  return mes < monthStr(0)
}
