import { createPinia, setActivePinia } from 'pinia'
import type { RouteLocationNormalized } from 'vue-router'
import { beforeEach, describe, expect, it } from 'vitest'
import { guard } from '@/router'
import { useAuthStore } from '@/stores/auth'
import type { User } from '@/api'

const to = (meta: RouteLocationNormalized['meta'], fullPath = '/alvo') =>
  ({ meta, fullPath }) as RouteLocationNormalized

const userWith = (permission: User['permission']): User => ({
  id: 1, name: 'M', email: 'm@x.com', permission, icon: null, banner: null, birth_date: null, created_at: '',
})

beforeEach(() => {
  localStorage.clear()
  setActivePinia(createPinia())
})

describe('guard', () => {
  it('rota pública sempre passa', () => {
    expect(guard(to({}))).toBe(true)
  })

  it('rota protegida sem login manda para o login guardando o destino', () => {
    expect(guard(to({ requiresAuth: true }, '/me/registrations'))).toEqual({
      name: 'login',
      query: { redirect: '/me/registrations' },
    })
  })

  it('usuário comum não entra em rota de organizador', () => {
    useAuthStore().user = userWith('comum')
    expect(guard(to({ requiresAuth: true, requiresOrganizer: true }))).toEqual({ name: 'home' })
  })

  it('organizador e admin entram', () => {
    const auth = useAuthStore()
    for (const permission of ['organizador', 'administrador'] as const) {
      auth.user = userWith(permission)
      expect(guard(to({ requiresAuth: true, requiresOrganizer: true }))).toBe(true)
    }
  })

  it('login e cadastro são só para visitantes', () => {
    expect(guard(to({ guestOnly: true }))).toBe(true)
    useAuthStore().user = userWith('comum')
    expect(guard(to({ guestOnly: true }))).toEqual({ name: 'home' })
  })

  it('painel de admin só para administrador', () => {
    const auth = useAuthStore()
    const admin = { requiresAuth: true, requiresAdmin: true }
    expect(guard(to(admin))).toEqual({ name: 'login', query: { redirect: '/alvo' } })
    for (const permission of ['comum', 'organizador'] as const) {
      auth.user = userWith(permission)
      expect(guard(to(admin))).toEqual({ name: 'home' })
    }
    auth.user = userWith('administrador')
    expect(guard(to(admin))).toBe(true)
  })
})
