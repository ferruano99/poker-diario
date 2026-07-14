// Fechas locales (YYYY-MM-DD) para la rutina diaria. Todo en hora local para
// evitar desfases de un día por UTC.

export function dateStr(offset: number): string {
  const d = new Date()
  d.setDate(d.getDate() + offset)
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

export function fmtDay(str: string): string {
  const d = new Date(str + 'T12:00:00')
  const base = d.toLocaleDateString('es-ES', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
  })
  if (str === dateStr(0)) return 'Hoy · ' + base
  if (str === dateStr(-1)) return 'Ayer · ' + base
  return d.toLocaleDateString('es-ES', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  })
}
