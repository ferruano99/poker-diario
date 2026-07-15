import { useState, type FormEvent } from 'react'

import { useFrases } from '../hooks/useFrases'

// Réplica de la tarjeta "Frases motivadoras" del Warmup en el legacy:
// navegación ‹ ›, lista completa con borrado, y el input para añadir.
export default function FraseCard() {
  const { phrases, total, idx, frase, prev, next, addPhrase, deletePhrase } = useFrases()
  const [texto, setTexto] = useState('')

  function submit(e: FormEvent): void {
    e.preventDefault()
    const value = texto.trim()
    if (!value) return
    addPhrase.mutate(value)
    setTexto('')
  }

  return (
    <div className="card">
      <div className="card-head">
        <div className="card-head-icon">💬</div>
        <h2>Frases motivadoras</h2>
        {total > 0 && (
          <span className="frase-count">
            {total} frase{total !== 1 ? 's' : ''}
          </span>
        )}
      </div>

      {total > 0 ? (
        <>
          <div className="frase-nav">
            <button className="btn btn-ghost btn-sm" onClick={prev} aria-label="Frase anterior">
              ‹
            </button>
            <div className="frase-active">
              <div className="frase-text">&quot;{frase}&quot;</div>
              <div className="frase-counter">
                {idx + 1} / {total}
              </div>
            </div>
            <button className="btn btn-ghost btn-sm" onClick={next} aria-label="Frase siguiente">
              ›
            </button>
          </div>
          <div className="frase-list">
            {phrases.map((p, i) => (
              <div key={p.id} className={`frase-list-item ${i === idx ? 'active' : ''}`}>
                <span className="fli-text">{p.frase}</span>
                <button
                  className="fli-del"
                  aria-label="Eliminar frase"
                  onClick={() => deletePhrase.mutate(p.id)}
                >
                  ×
                </button>
              </div>
            ))}
          </div>
        </>
      ) : (
        <div className="empty">Sin frases — añade una para motivarte antes de cada sesión</div>
      )}

      <form className="add-row" onSubmit={submit}>
        <input
          type="text"
          value={texto}
          placeholder="Ej: El proceso es el resultado…"
          onChange={(e) => setTexto(e.target.value)}
          aria-label="Añadir frase motivadora"
        />
        <button className="btn btn-sm btn-p" type="submit">
          +
        </button>
      </form>
    </div>
  )
}
