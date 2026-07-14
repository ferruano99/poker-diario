import { fmtDay } from '../lib/dates'

export default function DateNav({
  fecha,
  onChangeDay,
  onToday,
}: {
  fecha: string
  onChangeDay: (delta: number) => void
  onToday: () => void
}) {
  return (
    <div className="date-nav">
      <button onClick={() => onChangeDay(-1)} aria-label="Día anterior">
        ‹
      </button>
      <span className="dlabel">{fmtDay(fecha)}</span>
      <button className="today-btn" onClick={onToday}>
        Hoy
      </button>
      <button onClick={() => onChangeDay(1)} aria-label="Día siguiente">
        ›
      </button>
    </div>
  )
}
