// Réplica de starsHtml() del legacy: una fila de casillas numeradas 1..max,
// rellenas hasta `value`.
export default function RatingStars({ value, max = 10 }: { value: number; max?: number }) {
  return (
    <div className="hist-rating-stars">
      {Array.from({ length: max }, (_, i) => i + 1).map((n) => (
        <div key={n} className={`hist-star ${n <= value ? 'filled' : 'empty'}`}>
          {n <= value ? n : ''}
        </div>
      ))}
    </div>
  )
}
