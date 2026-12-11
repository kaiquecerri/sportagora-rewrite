import { tt } from '@/lib/i18n'
import { describeValidation, type ValidationItem } from '@/lib/messages'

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
  /** Campos de texto enviados junto do arquivo (multipart) */
  fields?: Record<string, string>
  query?: Query
}

const BASE_URL: string = import.meta.env.VITE_API_URL ?? '/api'

let onUnauthorized: (() => void) | null = null

/**
 * A sessão vive em cookies httpOnly (o JavaScript nunca vê o token). O cookie "sa_csrf" é legível de
 * propósito: ele devolve o valor no cabeçalho X-CSRF-Token (proteção CSRF) e avisa que há sessão.
 */
function readCookie(name: string): string | null {
  const match = document.cookie.split('; ').find((c) => c.startsWith(name + '='))
  return match ? decodeURIComponent(match.slice(name.length + 1)) : null
}

export function hasSession(): boolean {
  return readCookie('sa_csrf') !== null
}

// várias requisições com o token vencido renovam UMA vez só e esperam o mesmo resultado
let refreshing: Promise<boolean> | null = null

function refreshSession(): Promise<boolean> {
  refreshing ??= fetch(new URL(BASE_URL + '/auth/refresh', window.location.origin), { method: 'POST' })
    .then((r) => r.ok)
    .catch(() => false)
    .finally(() => {
      refreshing = null
    })
  return refreshing
}

/** Chamado quando a API devolve 401 para quem estava logado (token expirado, por exemplo). */
export function setUnauthorizedHandler(handler: (() => void) | null): void {
  onUnauthorized = handler
}

export function extractMessage(data: unknown, fallback: string): string {
  if (typeof data !== 'object' || data === null || !('detail' in data)) return fallback
  const detail = (data as { detail: unknown }).detail
  if (typeof detail === 'string') return tt(detail)
  if (Array.isArray(detail)) return describeValidation(detail as ValidationItem[]) || fallback
  return fallback
}

export async function request<T>(path: string, options: RequestOptions = {}, retried = false): Promise<T> {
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
    for (const [key, value] of Object.entries(options.fields ?? {})) body.append(key, value)
  } else if (options.form) {
    body = new URLSearchParams(options.form)
  } else if (options.body !== undefined) {
    headers['Content-Type'] = 'application/json'
    body = JSON.stringify(options.body)
  }
  const csrf = readCookie('sa_csrf')
  if (csrf && options.method && options.method !== 'GET') headers['X-CSRF-Token'] = csrf

  let response: Response
  try {
    response = await fetch(url, { method: options.method ?? 'GET', headers, body })
  } catch {
    throw new ApiError(0, tt('Não foi possível conectar ao servidor. Tente novamente.'))
  }

  if (response.status === 204) return undefined as T

  const data: unknown = await response.json().catch(() => null)
  if (!response.ok) {
    if (response.status === 401 && hasSession() && !path.startsWith('/auth/')) {
      // access token vencido: renova com o refresh token e repete o pedido uma vez
      if (!retried && (await refreshSession())) return request<T>(path, options, true)
      onUnauthorized?.()
    }
    throw new ApiError(response.status, extractMessage(data, tt('Erro {n}', { n: response.status })))
  }
  return data as T
}
