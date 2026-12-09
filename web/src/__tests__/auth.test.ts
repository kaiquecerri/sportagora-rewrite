import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { setToken } from '@/api/client'
import { useAuthStore } from '@/stores/auth'

const user = (permission: string) => ({
  id: 1, name: 'Maria', email: 'm@x.com', permission, icon: null, banner: null, created_at: '2030-01-01T00:00:00Z',
})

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
  setToken(null)
  setActivePinia(createPinia())
})
afterEach(() => vi.unstubAllGlobals())

describe('auth store', () => {
  it('login guarda o token, carrega o usuário e libera permissões', async () => {
    mockApi({
      'POST /auth/token': { status: 200, body: { access_token: 'jwt', token_type: 'bearer' } },
      'GET /users/me': { status: 200, body: user('organizador') },
    })
    const auth = useAuthStore()
    await auth.login('m@x.com', 'senha-forte-123')
    expect(auth.isLoggedIn).toBe(true)
    expect(auth.canOrganize).toBe(true)
    expect(auth.isAdmin).toBe(false)
    expect(localStorage.getItem('sportagora.token')).toBe('jwt')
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
    expect(localStorage.getItem('sportagora.token')).toBeNull()
  })

  it('signUp cria a conta e já entra', async () => {
    const fetchFn = mockApi({
      'POST /auth/register': { status: 201, body: user('comum') },
      'POST /auth/token': { status: 200, body: { access_token: 'jwt', token_type: 'bearer' } },
      'GET /users/me': { status: 200, body: user('comum') },
    })
    const auth = useAuthStore()
    await auth.signUp({ name: 'Maria', email: 'm@x.com', password: 'senha-forte-123' })
    expect(auth.isLoggedIn).toBe(true)
    expect(fetchFn).toHaveBeenCalledTimes(3)
  })

  it('init restaura a sessão do localStorage', async () => {
    localStorage.setItem('sportagora.token', 'jwt')
    mockApi({ 'GET /users/me': { status: 200, body: user('comum') } })
    const auth = useAuthStore()
    await auth.init()
    expect(auth.user?.name).toBe('Maria')
  })

  it('init com token inválido limpa a sessão', async () => {
    localStorage.setItem('sportagora.token', 'velho')
    mockApi({ 'GET /users/me': { status: 401, body: { detail: 'Não foi possível validar as credenciais' } } })
    const auth = useAuthStore()
    await auth.init()
    expect(auth.isLoggedIn).toBe(false)
    expect(localStorage.getItem('sportagora.token')).toBeNull()
  })

  it('logout limpa tudo', async () => {
    mockApi({
      'POST /auth/token': { status: 200, body: { access_token: 'jwt', token_type: 'bearer' } },
      'GET /users/me': { status: 200, body: user('comum') },
    })
    const auth = useAuthStore()
    await auth.login('m@x.com', 'senha-forte-123')
    auth.logout()
    expect(auth.isLoggedIn).toBe(false)
    expect(auth.token).toBeNull()
    expect(localStorage.getItem('sportagora.token')).toBeNull()
  })
})
