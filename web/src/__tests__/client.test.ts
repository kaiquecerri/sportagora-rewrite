import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError, extractMessage, request, setUnauthorizedHandler } from '@/api/client'

function mockFetch(status: number, body: unknown = null) {
  const fn = vi.fn().mockResolvedValue({
    status,
    ok: status >= 200 && status < 300,
    json: () => (body === null ? Promise.reject(new Error('sem corpo')) : Promise.resolve(body)),
  })
  vi.stubGlobal('fetch', fn)
  return fn
}

function setSession(on: boolean) {
  document.cookie = on ? 'sa_csrf=tok123; path=/' : 'sa_csrf=; max-age=0; path=/'
}

beforeEach(() => {
  setSession(false)
  setUnauthorizedHandler(null)
})
afterEach(() => vi.unstubAllGlobals())

describe('request', () => {
  it('monta a query ignorando valores vazios', async () => {
    const fetchFn = mockFetch(200, [])
    await request('/events', { query: { q: 'vôlei', uf: '', sport_id: undefined, limit: 12, x: null } })
    const url = fetchFn.mock.calls[0]![0] as URL
    expect(url.pathname).toBe('/api/events')
    expect(url.searchParams.get('q')).toBe('vôlei')
    expect(url.searchParams.get('limit')).toBe('12')
    expect(url.searchParams.has('uf')).toBe(false)
    expect(url.searchParams.has('sport_id')).toBe(false)
    expect(url.searchParams.has('x')).toBe(false)
  })

  it('envia JSON e o cabeçalho CSRF (o token fica no cookie httpOnly)', async () => {
    const fetchFn = mockFetch(201, { id: 1 })
    setSession(true)
    await request('/events', { method: 'POST', body: { title: 'x' } })
    const init = fetchFn.mock.calls[0]![1] as RequestInit
    expect(init.method).toBe('POST')
    expect(init.body).toBe('{"title":"x"}')
    expect(init.headers).toMatchObject({ 'Content-Type': 'application/json', 'X-CSRF-Token': 'tok123' })
    expect(init.headers).not.toHaveProperty('Authorization')
  })

  it('envia formulário (login OAuth2) sem Content-Type JSON', async () => {
    const fetchFn = mockFetch(200, { access_token: 't' })
    await request('/auth/token', { method: 'POST', form: { username: 'a@b.com', password: 'x' } })
    const init = fetchFn.mock.calls[0]![1] as RequestInit
    expect(init.body).toBeInstanceOf(URLSearchParams)
    expect((init.body as URLSearchParams).get('username')).toBe('a@b.com')
    expect(init.headers).not.toHaveProperty('Content-Type')
  })

  it('devolve undefined em 204', async () => {
    mockFetch(204)
    expect(await request('/events/1', { method: 'DELETE' })).toBeUndefined()
  })

  it('transforma erro da API em ApiError com a mensagem', async () => {
    mockFetch(409, { detail: 'E-mail já cadastrado' })
    await expect(request('/auth/register', { method: 'POST', body: {} })).rejects.toMatchObject({
      name: 'ApiError',
      status: 409,
      message: 'E-mail já cadastrado',
    })
  })

  it('erro de rede vira ApiError com status 0', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('failed')))
    const error = await request('/events').catch((e: unknown) => e)
    expect(error).toBeInstanceOf(ApiError)
    expect((error as ApiError).status).toBe(0)
  })

  it('401 com token chama o handler; sem token (login errado) não chama', async () => {
    const handler = vi.fn()
    setUnauthorizedHandler(handler)

    mockFetch(401, { detail: 'E-mail ou senha incorretos' })
    await request('/auth/token').catch(() => undefined)
    expect(handler).not.toHaveBeenCalled()

    setSession(true)
    await request('/users/me').catch(() => undefined) // 401 -> tenta renovar -> falha -> handler
    expect(handler).toHaveBeenCalledOnce()
  })
})

describe('extractMessage', () => {
  it('lê detail em texto', () => {
    expect(extractMessage({ detail: 'Erro x' }, 'fallback')).toBe('Erro x')
  })

  it('junta erros de validação do FastAPI (422) e remove o prefixo técnico', () => {
    const data = {
      detail: [
        { loc: ['body', 'email'], msg: 'value is not a valid email address', type: 'value_error' },
        { loc: ['body', 'starts_at'], msg: 'Value error, A data de início deve estar no futuro', type: 'value_error' },
      ],
    }
    expect(extractMessage(data, 'fallback')).toBe(
      'E-mail: Value is not a valid email address; Início: A data de início deve estar no futuro',
    )
  })

  it('usa o fallback quando não há detail', () => {
    expect(extractMessage(null, 'fallback')).toBe('fallback')
    expect(extractMessage({}, 'fallback')).toBe('fallback')
    expect(extractMessage({ detail: [] }, 'fallback')).toBe('fallback')
  })

  it('envia arquivo como multipart, sem fixar o Content-Type', async () => {
    const fetchFn = mockFetch(200, { id: 1 })
    setSession(true)
    const file = new File(['x'], 'foto.png', { type: 'image/png' })
    await request('/users/me/icon', { method: 'PUT', file })
    const init = fetchFn.mock.calls[0]![1] as RequestInit
    expect(init.method).toBe('PUT')
    expect(init.body).toBeInstanceOf(FormData)
    expect((init.body as FormData).get('file')).toBeInstanceOf(File)
    expect(init.headers).not.toHaveProperty('Content-Type') // o navegador põe o boundary
    expect(init.headers).toMatchObject({ 'X-CSRF-Token': 'tok123' })
  })
})
