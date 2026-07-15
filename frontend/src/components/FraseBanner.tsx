import { useFrases } from '../hooks/useFrases'

// Réplica del banner "dash-frase-banner" del legacy: solo la frase activa
// más un botón para pasar a la siguiente (sin ‹, a diferencia de Warmup).
export default function FraseBanner() {
  const { total, frase, next } = useFrases()

  if (total === 0 || !frase) return null

  return (
    <div className="frase-banner">
      <span className="fb-icon">💬</span>
      <span className="fb-text">&quot;{frase}&quot;</span>
      <button
        className="btn btn-ghost btn-sm"
        onClick={next}
        aria-label="Siguiente frase"
        title="Siguiente frase"
      >
        ›
      </button>
    </div>
  )
}
