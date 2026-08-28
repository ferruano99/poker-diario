// Cliente HTTP tipado del backend. Único sitio que sabe la URL base y el token.

export type Plan = 'free' | 'basic' | 'full'
export type Role = 'user' | 'admin'

export interface UserOut {
  id: number
  email: string
  plan: Plan
  role: Role
  activo: boolean
  created_at: string
  streak: number
}

export interface TokenOut {
  access_token: string
  refresh_token: string
  token_type: string
}

export interface PaginatedUsers {
  items: UserOut[]
  total: number
  limit: number
  offset: number
}

export type UserPatch = Partial<Pick<UserOut, 'plan' | 'role' | 'activo'>>

// ── Rutina (warmup) ──
export type HabitTipo = 'mental' | 'estudio'
export type SessionHabitTipo = HabitTipo | 'cool_extra'

export interface Habit {
  id: number
  tipo: SessionHabitTipo
  texto: string
  done: boolean
  orden: number
}

export interface Cooldown {
  rating: number | null
  energy: number | null
  bien: string
  error: string
  manana: string
}

export interface SessionOut {
  id: number
  fecha: string
  indice: number
  saved: boolean
  cool_saved: boolean
  habits: Habit[]
  cooldown: Cooldown | null
}

// ── Historial ──
export interface HistoryDay {
  fecha: string
  sessions: SessionOut[]
}

// ── Frases motivacionales ──
export interface MotivationalPhrase {
  id: number
  frase: string
}

// ── Objetivos del mes ──
export interface MonthItem {
  texto: string
  done: boolean
}

export interface MonthReview {
  fecha: string
  bien: string
  fallo: string
  ajuste: string
  celebrar: string
}

export interface MonthData {
  hvol: number | null
  hest: number | null
  hvol_real: number | null
  hest_real: number | null
  manos_obj: number | null
  topics: MonthItem[]
  rutina: MonthItem[]
  saved: boolean
  revisiones: MonthReview[]
}

export interface MonthOut {
  mes: string
  datos: MonthData
}

// ── Ajustes del usuario ──
export interface UserSettings {
  dark_mode: boolean
  dir_porque: string
  dismissed_month_alerts: string[]
}

// ── Dirección ──
export interface DirectionItem {
  id: number
  texto: string
  porque: string
  fecha_objetivo: string | null
  fecha: string
}

export interface DirectionOut {
  items: DirectionItem[]
  porque: string
}

export interface DirectionSnapshotItem {
  texto: string
  porque: string
  fecha_objetivo: string | null
  fecha: string
}

export interface DirectionSnapshot {
  fecha: string
  items: DirectionSnapshotItem[]
  porque: string
}

// ── Mejoras ──
export interface Mejora {
  id: number
  texto: string
  fecha: string
  archived: boolean
  from_cooldown: boolean
}

// ── Apuntes ──
export type NoteSource = 'manual' | 'docx_import' | 'trello_import'

export interface Note {
  id: number
  titulo: string
  contenido_md: string
  created_at: string
  updated_at: string
  source: NoteSource
  external_ref: string | null
  tags: string[]
}

export interface NoteInput {
  titulo: string
  contenido_md: string
  tags: string[]
}

export interface ImportPreviewNote {
  titulo: string
  contenido_md: string
  tags: string[]
}

export interface ImportPreviewOut {
  notes: ImportPreviewNote[]
  warnings: string[]
}

// ── Dashboard: PT4 y horas de estudio ──
export interface Pt4Day {
  fecha: string
  horas: number
  manos: number
}

export interface EstudioHoras {
  fecha: string
  horas: number | null
}

const BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000/api/v1'

const ACCESS_KEY = 'poker_access_token'
const REFRESH_KEY = 'poker_refresh_token'

export const tokenStore = {
  get access(): string | null {
    return localStorage.getItem(ACCESS_KEY)
  },
  set(tokens: TokenOut): void {
    localStorage.setItem(ACCESS_KEY, tokens.access_token)
    localStorage.setItem(REFRESH_KEY, tokens.refresh_token)
  },
  clear(): void {
    localStorage.removeItem(ACCESS_KEY)
    localStorage.removeItem(REFRESH_KEY)
  },
}

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

async function throwFromResponse(resp: Response): Promise<never> {
  let detail = resp.statusText
  try {
    const body: unknown = await resp.json()
    if (
      body &&
      typeof body === 'object' &&
      'detail' in body &&
      typeof body.detail === 'string'
    ) {
      detail = body.detail
    }
  } catch {
    // respuesta sin cuerpo JSON; nos quedamos con statusText
  }
  throw new ApiError(resp.status, detail)
}

function authHeaders(base?: HeadersInit): Headers {
  const headers = new Headers(base)
  const token = tokenStore.access
  if (token) headers.set('Authorization', `Bearer ${token}`)
  return headers
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = authHeaders(options.headers)
  headers.set('Content-Type', 'application/json')

  const resp = await fetch(`${BASE_URL}${path}`, { ...options, headers })

  if (!resp.ok) await throwFromResponse(resp)

  if (resp.status === 204) return undefined as T
  return (await resp.json()) as T
}

// Multipart (subida de archivos): sin Content-Type manual (lo pone el navegador).
async function upload<T>(path: string, form: FormData): Promise<T> {
  const resp = await fetch(`${BASE_URL}${path}`, {
    method: 'POST',
    headers: authHeaders(),
    body: form,
  })
  if (!resp.ok) await throwFromResponse(resp)
  return (await resp.json()) as T
}

// Descarga binaria (export a .docx): devuelve el blob con el token adjunto.
async function download(path: string): Promise<Blob> {
  const resp = await fetch(`${BASE_URL}${path}`, { headers: authHeaders() })
  if (!resp.ok) await throwFromResponse(resp)
  return resp.blob()
}

export const api = {
  login(email: string, password: string): Promise<TokenOut> {
    return request<TokenOut>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    })
  },
  me(): Promise<UserOut> {
    return request<UserOut>('/auth/me')
  },
  listUsers(limit = 50, offset = 0): Promise<PaginatedUsers> {
    return request<PaginatedUsers>(`/admin/users?limit=${limit}&offset=${offset}`)
  },
  updateUser(id: number, patch: UserPatch): Promise<UserOut> {
    return request<UserOut>(`/admin/users/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(patch),
    })
  },
  getDaySessions(fecha: string): Promise<SessionOut[]> {
    return request<SessionOut[]>(`/days/${fecha}/sessions`)
  },
  createSession(fecha: string): Promise<SessionOut> {
    return request<SessionOut>(`/days/${fecha}/sessions`, { method: 'POST' })
  },
  saveSession(id: number): Promise<SessionOut> {
    return request<SessionOut>(`/sessions/${id}`, {
      method: 'PATCH',
      body: JSON.stringify({ saved: true }),
    })
  },
  deleteSession(id: number): Promise<void> {
    return request<void>(`/sessions/${id}`, { method: 'DELETE' })
  },
  addHabit(sessionId: number, tipo: SessionHabitTipo, texto: string): Promise<Habit> {
    return request<Habit>(`/sessions/${sessionId}/habits`, {
      method: 'POST',
      body: JSON.stringify({ tipo, texto }),
    })
  },
  toggleHabit(sessionId: number, habitId: number, done: boolean): Promise<Habit> {
    return request<Habit>(`/sessions/${sessionId}/habits/${habitId}`, {
      method: 'PATCH',
      body: JSON.stringify({ done }),
    })
  },
  deleteHabit(sessionId: number, habitId: number): Promise<void> {
    return request<void>(`/sessions/${sessionId}/habits/${habitId}`, {
      method: 'DELETE',
    })
  },
  putCooldown(sessionId: number, cooldown: Cooldown): Promise<Cooldown> {
    return request<Cooldown>(`/sessions/${sessionId}/cooldown`, {
      method: 'PUT',
      body: JSON.stringify(cooldown),
    })
  },
  getHistory(from?: string, to?: string): Promise<HistoryDay[]> {
    const params = new URLSearchParams()
    if (from) params.set('from', from)
    if (to) params.set('to', to)
    const qs = params.toString()
    return request<HistoryDay[]>(`/history${qs ? `?${qs}` : ''}`)
  },
  listPhrases(): Promise<MotivationalPhrase[]> {
    return request<MotivationalPhrase[]>('/motivational-phrases')
  },
  addPhrase(frase: string): Promise<MotivationalPhrase> {
    return request<MotivationalPhrase>('/motivational-phrases', {
      method: 'POST',
      body: JSON.stringify({ frase }),
    })
  },
  deletePhrase(id: number): Promise<void> {
    return request<void>(`/motivational-phrases/${id}`, { method: 'DELETE' })
  },
  getMonth(mes: string): Promise<MonthOut> {
    return request<MonthOut>(`/months/${mes}`)
  },
  putMonth(mes: string, datos: MonthData): Promise<MonthOut> {
    return request<MonthOut>(`/months/${mes}`, {
      method: 'PUT',
      body: JSON.stringify(datos),
    })
  },
  listMonths(savedOnly = false): Promise<MonthOut[]> {
    return request<MonthOut[]>(`/months${savedOnly ? '?saved_only=true' : ''}`)
  },
  getSettings(): Promise<UserSettings> {
    return request<UserSettings>('/me/settings')
  },
  putSettings(patch: Partial<UserSettings>): Promise<UserSettings> {
    return request<UserSettings>('/me/settings', {
      method: 'PUT',
      body: JSON.stringify(patch),
    })
  },
  exportBackup(): Promise<Record<string, unknown>> {
    return request<Record<string, unknown>>('/me/export')
  },
  listEstudioHoras(from?: string, to?: string): Promise<EstudioHoras[]> {
    const params = new URLSearchParams()
    if (from) params.set('from', from)
    if (to) params.set('to', to)
    const qs = params.toString()
    return request<EstudioHoras[]>(`/estudio-horas${qs ? `?${qs}` : ''}`)
  },
  getDirection(): Promise<DirectionOut> {
    return request<DirectionOut>('/direction')
  },
  addDirectionItem(
    texto: string,
    porque: string,
    fecha_objetivo: string | null,
  ): Promise<DirectionItem> {
    return request<DirectionItem>('/direction/items', {
      method: 'POST',
      body: JSON.stringify({ texto, porque, fecha_objetivo }),
    })
  },
  deleteDirectionItem(id: number): Promise<void> {
    return request<void>(`/direction/items/${id}`, { method: 'DELETE' })
  },
  saveDirection(porque: string): Promise<DirectionOut> {
    return request<DirectionOut>('/direction/save', {
      method: 'PUT',
      body: JSON.stringify({ porque }),
    })
  },
  listDirectionSnapshots(): Promise<DirectionSnapshot[]> {
    return request<DirectionSnapshot[]>('/direction/snapshots')
  },
  listMejoras(archived?: boolean): Promise<Mejora[]> {
    const qs = archived === undefined ? '' : `?archived=${archived}`
    return request<Mejora[]>(`/mejoras${qs}`)
  },
  addMejora(texto: string, fecha: string): Promise<Mejora> {
    return request<Mejora>('/mejoras', {
      method: 'POST',
      body: JSON.stringify({ texto, fecha }),
    })
  },
  setMejoraArchived(id: number, archived: boolean): Promise<Mejora> {
    return request<Mejora>(`/mejoras/${id}`, {
      method: 'PATCH',
      body: JSON.stringify({ archived }),
    })
  },
  deleteMejora(id: number): Promise<void> {
    return request<void>(`/mejoras/${id}`, { method: 'DELETE' })
  },
  listPt4(from?: string, to?: string): Promise<Pt4Day[]> {
    const params = new URLSearchParams()
    if (from) params.set('from', from)
    if (to) params.set('to', to)
    const qs = params.toString()
    return request<Pt4Day[]>(`/pt4${qs ? `?${qs}` : ''}`)
  },
  importPt4(content: string): Promise<{ imported_days: number }> {
    return request<{ imported_days: number }>('/pt4/import', {
      method: 'POST',
      body: JSON.stringify({ content }),
    })
  },
  deletePt4Day(fecha: string): Promise<void> {
    return request<void>(`/days/${fecha}/pt4`, { method: 'DELETE' })
  },
  getEstudioHoras(fecha: string): Promise<EstudioHoras> {
    return request<EstudioHoras>(`/days/${fecha}/estudio-horas`)
  },
  putEstudioHoras(fecha: string, horas: number | null): Promise<EstudioHoras> {
    return request<EstudioHoras>(`/days/${fecha}/estudio-horas`, {
      method: 'PUT',
      body: JSON.stringify({ horas }),
    })
  },
  listNotes(params: { tag?: string; q?: string } = {}): Promise<Note[]> {
    const qs = new URLSearchParams()
    if (params.tag) qs.set('tag', params.tag)
    if (params.q) qs.set('q', params.q)
    const suffix = qs.toString()
    return request<Note[]>(`/notes${suffix ? `?${suffix}` : ''}`)
  },
  getNote(id: number): Promise<Note> {
    return request<Note>(`/notes/${id}`)
  },
  createNote(body: NoteInput): Promise<Note> {
    return request<Note>('/notes', { method: 'POST', body: JSON.stringify(body) })
  },
  updateNote(id: number, patch: Partial<NoteInput>): Promise<Note> {
    return request<Note>(`/notes/${id}`, { method: 'PATCH', body: JSON.stringify(patch) })
  },
  deleteNote(id: number): Promise<void> {
    return request<void>(`/notes/${id}`, { method: 'DELETE' })
  },
  importDocxPreview(file: File): Promise<ImportPreviewOut> {
    const form = new FormData()
    form.append('file', file)
    return upload<ImportPreviewOut>('/notes/import/docx', form)
  },
  importDocxConfirm(notes: ImportPreviewNote[]): Promise<Note[]> {
    return request<Note[]>('/notes/import/docx/confirm', {
      method: 'POST',
      body: JSON.stringify({ notes }),
    })
  },
  exportNoteDocx(id: number): Promise<Blob> {
    return download(`/notes/${id}/export/docx`)
  },
  exportNotesDocx(opts: { tag?: string; ids?: number[] } = {}): Promise<Blob> {
    const qs = new URLSearchParams()
    if (opts.tag) qs.set('tag', opts.tag)
    if (opts.ids && opts.ids.length) qs.set('ids', opts.ids.join(','))
    const suffix = qs.toString()
    return download(`/notes/export/docx${suffix ? `?${suffix}` : ''}`)
  },
}

// Fuerza la descarga de un blob en el navegador con el nombre dado.
export function saveBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}
