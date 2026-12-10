import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useAuthStore } from '@/stores/auth'

const user = (permission: string) => ({
  id: 1, name: 'Maria', email: 'm@x.com', permission, icon: null, banner: null, created_at: '2030-01-01T00:00:00Z',
})

function clearCookies() {
  document.cookie.split('; ').forEach((c) => (document.cookie = c.split('=')[0] + '=; max-age=0; path=/'))
}

/** fetch falso que responde por rota. */
function mockApi(routes: Record<string, { status: number; body?: unknown }>) {
  const fn = vi.fn((url: URL, init?: RequestInit) => {
    const key = `${init?.method ?? 'GET'} ${url.pathname.replace('/api', '')}`
    const r = routes[key] ?? { status: 404, body: { detail: 'não mockado: ' + key } }
    return Promise.resolve({
      status: r.status,
      ok: r.status >= 200 && r.status < 300,
      json: () => Promise.resolve(r.body ?? null),
    })
  })
  vi.stubGlobal('fetch', fn)
  return fn
}

beforeEach(() => {
  localStorage.clear()
  clearCookies()
  setActivePinia(createPinia())
})
afterEach(() => vi.unstubAllGlobals())

describe('auth store', () => {
  it('login carrega o usuário e libera permissões', async () => {
    mockApi({
      'POST /auth/token': { status: 200, body: { access_token: 'jwt', token_type: 'bearer' } },
      'GET /users/me': { status: 200, body: user('organizador') },
    })
    const auth = useAuthStore()
    await auth.login('m@x.com', 'senha-forte-123')
    expect(auth.isLoggedIn).toBe(true)
    expect(auth.canOrganize).toBe(true)
    expect(auth.isAdmin).toBe(false)
    expect(localStorage.length).toBe(0) // o token nunca vai para o localStorage
  })

  it('usuário comum não pode organizar', async () => {
    mockApi({
      'POST /auth/token': { status: 200, body: { access_token: 'jwt', token_type: 'bearer' } },
      'GET /users/me': { status: 200, body: user('comum') },
    })
    const auth = useAuthStore()
    await auth.login('m@x.com', 'senha-forte-123')
    expect(auth.canOrganize).toBe(false)
  })

  it('senha errada não deixa sessão nenhuma', async () => {
    mockApi({ 'POST /auth/token': { status: 401, body: { detail: 'E-mail ou senha incorretos' } } })
    const auth = useAuthStore()
    await expect(auth.login('m@x.com', 'errada')).rejects.toThrow('E-mail ou senha incorretos')
    expect(auth.isLoggedIn).toBe(false)
  })

  it('signUp cria a conta mas não entra (falta confirmar o e-mail)', async () => {
    const fetchFn = mockApi({
      'POST /auth/register': { status: 202, body: { message: 'Enviamos um link' } },
    })
    const auth = useAuthStore()
    const message = await auth.signUp({ name: 'Maria', email: 'm@x.com', password: 'senha-forte-123', birth_date: '2000-01-01', accept_terms: true })
    expect(message).toBe('Enviamos um link')
    expect(auth.isLoggedIn).toBe(false)
    expect(fetchFn).toHaveBeenCalledTimes(1)
  })

  it('init restaura a sessão quando há cookie de sessão', async () => {
    document.cookie = 'sa_csrf=abc; path=/'
    mockApi({ 'GET /users/me': { status: 200, body: user('comum') } })
    const auth = useAuthStore()
    await auth.init()
    expect(auth.user?.name).toBe('Maria')
  })

  it('init sem cookie não chama a API', async () => {
    const fetchFn = mockApi({})
    const auth = useAuthStore()
    await auth.init()
    expect(auth.isLoggedIn).toBe(false)
    expect(fetchFn).not.toHaveBeenCalled()
  })

  it('token vencido: renova pelo refresh e repete o pedido', async () => {
    document.cookie = 'sa_csrf=abc; path=/'
    let me = 0
    const fetchFn = vi.fn((url: URL, init?: RequestInit) => {
      const key = `${init?.method ?? 'GET'} ${url.pathname.replace('/api', '')}`
      let status = 200
      let body: unknown = user('comum')
      if (key === 'GET /users/me' && ++me === 1) { status = 401; body = { detail: 'expirou' } }
      if (key === 'POST /auth/refresh') body = { access_token: 'novo' }
      return Promise.resolve({ status, ok: status === 200, json: () => Promise.resolve(body) })
    })
    vi.stubGlobal('fetch', fetchFn)
    const auth = useAuthStore()
    await auth.init()
    expect(auth.user?.name).toBe('Maria')
    expect(fetchFn).toHaveBeenCalledTimes(3) // me (401) -> refresh -> me
  })

  it('refresh falhou: sessão encerrada', async () => {
    document.cookie = 'sa_csrf=abc; path=/'
    mockApi({
      'GET /users/me': { status: 401, body: { detail: 'expirou' } },
      'POST /auth/refresh': { status: 401, body: { detail: 'Sessão expirada' } },
    })
    const auth = useAuthStore()
    await auth.init()
    expect(auth.isLoggedIn).toBe(false)
  })

  it('pedidos que alteram dados levam o cabeçalho CSRF', async () => {
    document.cookie = 'sa_csrf=abc; path=/'
    const fetchFn = mockApi({ 'POST /auth/logout': { status: 204 } })
    const auth = useAuthStore()
    await auth.logout()
    expect((fetchFn.mock.calls[0]![1] as RequestInit).headers).toMatchObject({ 'X-CSRF-Token': 'abc' })
  })

  it('logout limpa tudo', async () => {
    mockApi({
      'POST /auth/token': { status: 200, body: { access_token: 'jwt', token_type: 'bearer' } },
      'GET /users/me': { status: 200, body: user('comum') },
    })
    const auth = useAuthStore()
    await auth.login('m@x.com', 'senha-forte-123')
    await auth.logout()
    expect(auth.isLoggedIn).toBe(false)
  })
})
