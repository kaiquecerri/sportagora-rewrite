export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

type QueryValue = string | number | boolean | null | undefined
type Query = Record<string, QueryValue>

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  /** Corpo JSON */
  body?: unknown
  /** Corpo de formulário (usado só pelo login OAuth2) */
  form?: Record<string, string>
  /** Upload de arquivo (multipart). O navegador define o Content-Type com o boundary. */
  file?: File
  query?: Query
}

const BASE_URL: string = import.meta.env.VITE_API_URL ?? '/api'

let token: string | null = null
let onUnauthorized: (() => void) | null = null

export function setToken(value: string | null): void {
  token = value
}

/** Chamado quando a API devolve 401 para quem estava logado (token expirado, por exemplo). */
export function setUnauthorizedHandler(handler: (() => void) | null): void {
  onUnauthorized = handler
}

interface ValidationItem {
  loc?: (string | number)[]
  msg?: string
}

export function extractMessage(data: unknown, fallback: string): string {
  if (typeof data !== 'object' || data === null || !('detail' in data)) return fallback
  const detail = (data as { detail: unknown }).detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return (
      (detail as ValidationItem[])
        .map((item) => {
          const field = item.loc?.slice(1).join('.')
          const msg = (item.msg ?? '').replace(/^Value error, /, '')
          return field ? `${field}: ${msg}` : msg
        })
        .filter(Boolean)
        .join('; ') || fallback
    )
  }
  return fallback
}

export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const url = new URL(BASE_URL + path, window.location.origin)
  for (const [key, value] of Object.entries(options.query ?? {})) {
    if (value !== undefined && value !== null && value !== '') {
      url.searchParams.set(key, String(value))
    }
  }

  const headers: Record<string, string> = {}
  let body: BodyInit | undefined
  if (options.file) {
    body = new FormData()
    body.append('file', options.file)
  } else if (options.form) {
    body = new URLSearchParams(options.form)
  } else if (options.body !== undefined) {
    headers['Content-Type'] = 'application/json'
    body = JSON.stringify(options.body)
  }
  if (token) headers['Authorization'] = `Bearer ${token}`

  let response: Response
  try {
    response = await fetch(url, { method: options.method ?? 'GET', headers, body })
  } catch {
    throw new ApiError(0, 'Não foi possível conectar ao servidor. Tente novamente.')
  }

  if (response.status === 204) return undefined as T

  const data: unknown = await response.json().catch(() => null)
  if (!response.ok) {
    if (response.status === 401 && token && onUnauthorized) onUnauthorized()
    throw new ApiError(response.status, extractMessage(data, `Erro ${response.status}`))
  }
  return data as T
}
