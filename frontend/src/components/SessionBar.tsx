import type { SessionOut } from '../lib/api'

export default function SessionBar({
  sessions,
  idx,
  onSelect,
  onCreate,
  onDelete,
  creating,
  deleting,
}: {
  sessions: SessionOut[]
  idx: number
  onSelect: (i: number) => void
  onCreate: () => void
  onDelete: (sessionId: number) => void
  creating: boolean
  deleting: boolean
}) {
  const current = sessions[idx]
  return (
    <div className="session-bar">
      <span className="slabel">Sesión:</span>
      {sessions.map((s, i) => (
        <button
          key={s.id}
          className={`sess-btn ${i === idx ? 'active' : ''}`}
          onClick={() => onSelect(i)}
        >
          Sesión {i + 1}
        </button>
      ))}
      <button className="sess-new-btn" disabled={creating} onClick={onCreate}>
        ➕ Nueva sesión
      </button>
      {sessions.length > 1 && current && (
        <button
          className="sess-del-btn"
          title="Borrar esta sesión"
          disabled={deleting}
          onClick={() => {
            if (window.confirm(`¿Borrar sesión ${idx + 1}? Se perderán sus datos.`)) {
              onDelete(current.id)
            }
          }}
        >
          ✕
        </button>
      )}
    </div>
  )
}
