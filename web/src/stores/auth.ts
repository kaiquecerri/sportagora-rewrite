import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { api, type SignUpInput, type User } from '@/api'
import { setToken } from '@/api/client'

const STORAGE_KEY = 'sportagora.token'

export const useAuthStore = defineStore('auth', () => {
  const token = ref<string | null>(localStorage.getItem(STORAGE_KEY))
  const user = ref<User | null>(null)
  setToken(token.value)

  const isLoggedIn = computed(() => user.value !== null)
  const isAdmin = computed(() => user.value?.permission === 'administrador')
  const canOrganize = computed(
    () => user.value?.permission === 'organizador' || user.value?.permission === 'administrador',
  )

  function setSession(value: string | null): void {
    token.value = value
    setToken(value)
    if (value) localStorage.setItem(STORAGE_KEY, value)
    else localStorage.removeItem(STORAGE_KEY)
  }

  /** Chamado uma vez ao iniciar o app: restaura o usuário se houver token salvo. */
  async function init(): Promise<void> {
    if (!token.value) return
    try {
      user.value = await api.me()
    } catch {
      logout()
    }
  }

  async function login(email: string, password: string): Promise<void> {
    const { access_token } = await api.login(email, password)
    setSession(access_token)
    try {
      user.value = await api.me()
    } catch (error) {
      logout()
      throw error
    }
  }

  /** Cria a conta. Ela só pode entrar depois de confirmar o e-mail, então não há login aqui. */
  async function signUp(data: SignUpInput): Promise<string> {
    return (await api.signUp(data)).message
  }

  /** Atualiza o usuário logado (ex.: depois de trocar a foto). */
  function setUser(value: User): void {
    user.value = value
  }

  function logout(): void {
    user.value = null
    setSession(null)
  }

  return { user, token, isLoggedIn, isAdmin, canOrganize, init, setUser, login, signUp, logout }
})
