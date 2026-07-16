import { useState } from 'react'

import type { MonthData, MonthReview } from '../lib/api'
import { dateStr } from '../lib/dates'
import { capitalize, fmtMonth } from '../lib/months'

// Modal "Revisión del mes" del legacy (openReview/saveReview): cuatro preguntas
// y un subtítulo con el progreso real contra el objetivo.
export default function MonthReviewModal({
  mes,
  datos,
  onSave,
  onClose,
}: {
  mes: string
  datos: MonthData
  onSave: (review: MonthReview) => void
  onClose: () => void
}) {
  const [bien, setBien] = useState('')
  const [fallo, setFallo] = useState('')
  const [ajuste, setAjuste] = useState('')
  const [celebrar, setCelebrar] = useState('')

  const sub =
    datos.hvol && datos.hvol_real
      ? `Volumen: ${datos.hvol_real}h de ${datos.hvol}h objetivo (${Math.round(
          (datos.hvol_real / datos.hvol) * 100,
        )}%) · Estudio: ${datos.hest_real ?? 0}h de ${datos.hest ?? 0}h`
      : ''

  return (
    <div
      className="modal-ov"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose()
      }}
      role="dialog"
      aria-modal="true"
      aria-label={`Revisión de ${fmtMonth(mes)}`}
    >
      <div className="modal">
        <div className="modal-head">
          <h3>Revisión · {capitalize(fmtMonth(mes))}</h3>
          {sub && <p>{sub}</p>}
        </div>

        <div className="modal-body">
          <div>
            <label htmlFor="rev-bien">¿Qué ha ido bien este mes? (celebra)</label>
            <textarea
              id="rev-bien"
              rows={2}
              value={bien}
              onChange={(e) => setBien(e.target.value)}
              placeholder="Lo que conseguiste, los hábitos que cumpliste..."
            />
          </div>
          <div>
            <label htmlFor="rev-fallo">¿Qué ha fallado? (sin excusas)</label>
            <textarea
              id="rev-fallo"
              rows={2}
              value={fallo}
              onChange={(e) => setFallo(e.target.value)}
              placeholder="Qué no hiciste, dónde te engañaste..."
            />
          </div>
          <div>
            <label htmlFor="rev-ajuste">¿Qué ajustas el mes que viene?</label>
            <textarea
              id="rev-ajuste"
              rows={2}
              value={ajuste}
              onChange={(e) => setAjuste(e.target.value)}
              placeholder="Objetivos, precio a pagar, cambios en rutina..."
            />
          </div>
          <div>
            <label htmlFor="rev-celebrar">¿Una cosa que celebrar?</label>
            <textarea
              id="rev-celebrar"
              rows={1}
              value={celebrar}
              onChange={(e) => setCelebrar(e.target.value)}
              placeholder="Algo positivo, aunque sea pequeño..."
            />
          </div>
        </div>

        <div className="modal-foot">
          <button className="btn btn-ghost btn-sm" onClick={onClose}>
            Cancelar
          </button>
          <button
            className="btn btn-p btn-sm"
            onClick={() =>
              onSave({ fecha: dateStr(0), bien, fallo, ajuste, celebrar })
            }
          >
            Guardar revisión
          </button>
        </div>
      </div>
    </div>
  )
}
