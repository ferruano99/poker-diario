import { useState } from 'react'

import { ApiError, api } from '../lib/api'
import { dateStr } from '../lib/dates'
import { useDarkMode } from '../hooks/useDarkMode'

export default function ConfigPage() {
  const { darkMode, toggle, isPending } = useDarkMode()
  const [exportError, setExportError] = useState<string | null>(null)
  const [exporting, setExporting] = useState(false)

  async function onExport(): Promise<void> {
    setExportError(null)
    setExporting(true)
    try {
      const data = await api.exportBackup()
      const json = JSON.stringify(data, null, 2)
      const blob = new Blob([json], { type: 'application/json' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `poker-diario-backup-${dateStr(0)}.json`
      a.click()
      URL.revokeObjectURL(url)
    } catch (err) {
      setExportError(err instanceof ApiError ? err.message : 'No se pudo exportar el backup')
    } finally {
      setExporting(false)
    }
  }

  return (
    <div>
      <div className="card">
        <div className="card-head">
          <div className="card-head-icon">🌙</div>
          <h2>Apariencia</h2>
        </div>
        <div className="card-body">
          <div className="dm-row">
            <div>
              <div className="dm-title">Modo oscuro</div>
              <div className="dm-sub">Cambia entre tema claro y oscuro</div>
            </div>
            <button
              className={`dm-toggle ${darkMode ? 'on' : ''}`}
              role="switch"
              aria-checked={darkMode}
              aria-label="Modo oscuro"
              disabled={isPending}
              onClick={toggle}
            >
              <span className="dm-thumb" />
            </button>
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-head">
          <div className="card-head-icon">📤</div>
          <h2>Exportar datos</h2>
        </div>
        <div className="card-body">
          <p style={{ fontSize: 13, color: 'var(--muted)', lineHeight: 1.6, marginBottom: 14 }}>
            Descarga una copia de seguridad con todos tus datos: sesiones, cooldowns,
            historial, objetivos y dirección.
          </p>
          <button className="btn btn-p" disabled={exporting} onClick={onExport}>
            📥 {exporting ? 'Exportando…' : 'Descargar backup (.json)'}
          </button>
          {exportError && (
            <p className="alert" role="alert" style={{ marginTop: 10 }}>
              {exportError}
            </p>
          )}
        </div>
      </div>
    </div>
  )
}
