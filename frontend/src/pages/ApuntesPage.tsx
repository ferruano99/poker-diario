import { useMemo, useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { useAuth } from '../auth/AuthContext'
import {
  ApiError,
  api,
  saveBlob,
  type ImportPreviewOut,
  type Note,
} from '../lib/api'

function parseTags(text: string): string[] {
  return text
    .split(',')
    .map((t) => t.trim())
    .filter(Boolean)
}

export default function ApuntesPage() {
  const { user } = useAuth()
  const queryClient = useQueryClient()

  // Gating de UI (el backend es la fuente de verdad): apuntes = basic/full.
  const canExport = user?.plan === 'basic' || user?.plan === 'full'
  const canImport = user?.plan === 'full'

  const { data, isLoading, error } = useQuery({
    queryKey: ['notes'],
    queryFn: () => api.listNotes(),
  })
  const notes = useMemo(() => data ?? [], [data])

  const [q, setQ] = useState('')
  const [tagFilter, setTagFilter] = useState<string | null>(null)

  // Editor: null = ninguno; -1 = nuevo; id = editando ese apunte.
  const [editingId, setEditingId] = useState<number | null>(null)
  const [fTitulo, setFTitulo] = useState('')
  const [fTags, setFTags] = useState('')
  const [fContenido, setFContenido] = useState('')

  const [preview, setPreview] = useState<ImportPreviewOut | null>(null)
  const fileInput = useRef<HTMLInputElement>(null)

  function invalidate(): void {
    void queryClient.invalidateQueries({ queryKey: ['notes'] })
  }

  const allTags = useMemo(() => {
    const set = new Set<string>()
    notes.forEach((n) => n.tags.forEach((t) => set.add(t)))
    return [...set].sort()
  }, [notes])

  const filtered = useMemo(() => {
    const needle = q.trim().toLowerCase()
    return notes.filter((n) => {
      if (tagFilter && !n.tags.includes(tagFilter)) return false
      if (!needle) return true
      return (
        n.titulo.toLowerCase().includes(needle) ||
        n.contenido_md.toLowerCase().includes(needle)
      )
    })
  }, [notes, q, tagFilter])

  function openNew(): void {
    setEditingId(-1)
    setFTitulo('')
    setFTags('')
    setFContenido('')
  }

  function openEdit(note: Note): void {
    setEditingId(note.id)
    setFTitulo(note.titulo)
    setFTags(note.tags.join(', '))
    setFContenido(note.contenido_md)
  }

  function closeEditor(): void {
    setEditingId(null)
  }

  const saveMut = useMutation({
    mutationFn: () => {
      const body = {
        titulo: fTitulo.trim(),
        contenido_md: fContenido,
        tags: parseTags(fTags),
      }
      return editingId && editingId > 0
        ? api.updateNote(editingId, body)
        : api.createNote(body)
    },
    onSuccess: () => {
      closeEditor()
      invalidate()
    },
  })

  const deleteMut = useMutation({
    mutationFn: (id: number) => api.deleteNote(id),
    onSuccess: invalidate,
  })

  const confirmImportMut = useMutation({
    mutationFn: () => api.importDocxConfirm(preview?.notes ?? []),
    onSuccess: () => {
      setPreview(null)
      invalidate()
    },
  })

  const previewMut = useMutation({
    mutationFn: (file: File) => api.importDocxPreview(file),
    onSuccess: (result) => setPreview(result),
  })

  async function exportOne(note: Note): Promise<void> {
    const blob = await api.exportNoteDocx(note.id)
    saveBlob(blob, `${note.titulo || 'apunte'}.docx`)
  }

  async function exportByTag(): Promise<void> {
    if (!tagFilter) return
    const blob = await api.exportNotesDocx({ tag: tagFilter })
    saveBlob(blob, `apuntes-${tagFilter}.docx`)
  }

  function onSave(): void {
    if (!fTitulo.trim()) return
    saveMut.mutate()
  }

  function onPickFile(e: React.ChangeEvent<HTMLInputElement>): void {
    const file = e.target.files?.[0]
    if (file) previewMut.mutate(file)
    e.target.value = '' // permite re-subir el mismo archivo
  }

  return (
    <div>
      <div className="card-head" style={{ marginBottom: 12 }}>
        <div className="card-head-icon">📝</div>
        <h2>Apuntes</h2>
        <span className="spacer" style={{ flex: 1 }} />
        <button className="btn btn-sm btn-p" onClick={openNew}>
          + Nuevo apunte
        </button>
        {canImport && (
          <>
            <button
              className="btn btn-sm"
              disabled={previewMut.isPending}
              onClick={() => fileInput.current?.click()}
            >
              ⬆️ Importar Word
            </button>
            <input
              ref={fileInput}
              type="file"
              accept=".docx"
              style={{ display: 'none' }}
              onChange={onPickFile}
            />
          </>
        )}
      </div>

      {error && (
        <p className="alert" role="alert">
          {error instanceof ApiError ? error.message : 'No se pudieron cargar los apuntes'}
        </p>
      )}
      {previewMut.isError && (
        <p className="alert" role="alert">
          {previewMut.error instanceof ApiError
            ? previewMut.error.message
            : 'No se pudo leer el archivo'}
        </p>
      )}

      {/* Previsualización de import Word */}
      {preview && (
        <div className="card" style={{ marginBottom: 12 }}>
          <div className="card-head">
            <div className="card-head-icon">👁️</div>
            <h2>Previsualización de importación</h2>
          </div>
          <div className="card-body">
            {preview.warnings.map((w) => (
              <p key={w} className="alert" role="alert">
                {w}
              </p>
            ))}
            <p style={{ color: 'var(--muted)' }}>
              Se crearán {preview.notes.length} apunte(s):
            </p>
            <ul>
              {preview.notes.map((n, i) => (
                <li key={i}>
                  <strong>{n.titulo}</strong>
                  {n.tags.length > 0 && ` — ${n.tags.join(', ')}`}
                </li>
              ))}
            </ul>
            <div className="btn-row">
              <button
                className="btn btn-p"
                disabled={confirmImportMut.isPending || preview.notes.length === 0}
                onClick={() => confirmImportMut.mutate()}
              >
                ✅ Confirmar importación
              </button>
              <button className="btn" onClick={() => setPreview(null)}>
                Cancelar
              </button>
            </div>
            {confirmImportMut.isError && (
              <p className="alert" role="alert">
                {confirmImportMut.error instanceof ApiError
                  ? confirmImportMut.error.message
                  : 'No se pudo importar'}
              </p>
            )}
          </div>
        </div>
      )}

      {/* Editor */}
      {editingId !== null && (
        <div className="card" style={{ marginBottom: 12 }}>
          <div className="card-head">
            <div className="card-head-icon">{editingId > 0 ? '✏️' : '🆕'}</div>
            <h2>{editingId > 0 ? 'Editar apunte' : 'Nuevo apunte'}</h2>
          </div>
          <div className="card-body">
            <div className="cool-field">
              <label htmlFor="ap-titulo">Título</label>
              <input
                id="ap-titulo"
                type="text"
                value={fTitulo}
                onChange={(e) => setFTitulo(e.target.value)}
                placeholder="Ej: Rangos de apertura"
              />
            </div>
            <div className="cool-field">
              <label htmlFor="ap-tags">Tags (separados por comas)</label>
              <input
                id="ap-tags"
                type="text"
                value={fTags}
                onChange={(e) => setFTags(e.target.value)}
                placeholder="preflop, btn, teoría"
              />
            </div>
            <div className="cool-field">
              <label htmlFor="ap-contenido">Contenido (markdown)</label>
              <textarea
                id="ap-contenido"
                rows={12}
                value={fContenido}
                onChange={(e) => setFContenido(e.target.value)}
                placeholder={'## Sección\n\nTexto en **negrita** o *cursiva*.\n\n- lista\n- de puntos'}
              />
            </div>
            <div className="btn-row">
              <button className="btn btn-p" disabled={saveMut.isPending} onClick={onSave}>
                💾 Guardar
              </button>
              <button className="btn" onClick={closeEditor}>
                Cancelar
              </button>
            </div>
            {saveMut.isError && (
              <p className="alert" role="alert">
                {saveMut.error instanceof ApiError ? saveMut.error.message : 'No se pudo guardar'}
              </p>
            )}
          </div>
        </div>
      )}

      {/* Toolbar de búsqueda y filtro */}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, alignItems: 'center', marginBottom: 12 }}>
        <input
          type="search"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="🔍 Buscar en título o contenido…"
          style={{ flex: '1 1 220px' }}
          aria-label="Buscar apuntes"
        />
        {tagFilter && canExport && (
          <button className="btn btn-sm" onClick={() => void exportByTag()}>
            ⬇️ Exportar «{tagFilter}» a Word
          </button>
        )}
      </div>

      {allTags.length > 0 && (
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginBottom: 12 }}>
          <button
            className={`btn btn-sm ${tagFilter === null ? 'btn-p' : ''}`}
            onClick={() => setTagFilter(null)}
          >
            Todos
          </button>
          {allTags.map((t) => (
            <button
              key={t}
              className={`btn btn-sm ${tagFilter === t ? 'btn-p' : ''}`}
              onClick={() => setTagFilter(t)}
            >
              #{t}
            </button>
          ))}
        </div>
      )}

      {/* Lista */}
      {isLoading && <p>Cargando…</p>}
      {!isLoading && filtered.length === 0 && (
        <div className="empty">
          {notes.length === 0 ? 'Aún no tienes apuntes — crea el primero' : 'Sin resultados'}
        </div>
      )}

      {filtered.map((note) => (
        <div key={note.id} className="card" style={{ marginBottom: 8 }}>
          <div className="card-body">
            <div style={{ display: 'flex', alignItems: 'flex-start', gap: 8 }}>
              <div style={{ flex: 1 }}>
                <h3 style={{ margin: 0 }}>{note.titulo}</h3>
                {note.tags.length > 0 && (
                  <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', margin: '6px 0' }}>
                    {note.tags.map((t) => (
                      <span
                        key={t}
                        style={{
                          fontSize: 11,
                          background: 'var(--chip-bg, #eef2ff)',
                          color: 'var(--chip-fg, #3730a3)',
                          borderRadius: 999,
                          padding: '2px 8px',
                        }}
                      >
                        #{t}
                      </span>
                    ))}
                  </div>
                )}
                {note.contenido_md.trim() && (
                  <p style={{ color: 'var(--muted)', margin: '4px 0', whiteSpace: 'pre-wrap' }}>
                    {note.contenido_md.slice(0, 200)}
                    {note.contenido_md.length > 200 ? '…' : ''}
                  </p>
                )}
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                <button className="btn btn-sm" onClick={() => openEdit(note)}>
                  ✏️ Editar
                </button>
                {canExport && (
                  <button className="btn btn-sm" onClick={() => void exportOne(note)}>
                    ⬇️ Word
                  </button>
                )}
                <button
                  className="btn btn-sm"
                  disabled={deleteMut.isPending}
                  onClick={() => {
                    if (confirm(`¿Borrar «${note.titulo}»?`)) deleteMut.mutate(note.id)
                  }}
                >
                  🗑 Borrar
                </button>
              </div>
            </div>
          </div>
        </div>
      ))}
    </div>
  )
}
