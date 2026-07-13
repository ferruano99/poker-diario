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

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers)
  headers.set('Content-Type', 'application/json')
  const token = tokenStore.access
  if (token) headers.set('Authorization', `Bearer ${token}`)

  const resp = await fetch(`${BASE_URL}${path}`, { ...options, headers })

  if (!resp.ok) {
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

  if (resp.status === 204) return undefined as T
  return (await resp.json()) as T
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
}
