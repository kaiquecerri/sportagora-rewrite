import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { api, type SignUpInput, type User } from '@/api'
import { hasSession } from '@/api/client'

/**
 * O token NÃO fica em localStorage: a API grava a sessão em cookies httpOnly (inacessíveis ao
 * JavaScript, o que bloqueia o roubo por XSS) e renova sozinha com o refresh token.
 */
export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)

  const isLoggedIn = computed(() => user.value !== null)
  const isAdmin = computed(() => user.value?.permission === 'administrador')
  const canOrganize = computed(
    () => user.value?.permission === 'organizador' || user.value?.permission === 'administrador',
  )

  /** Chamado uma vez ao iniciar o app: restaura o usuário se houver sessão (cookie). */
  async function init(): Promise<void> {
    if (!hasSession()) return
    try {
      user.value = await api.me()
    } catch {
      user.value = null
    }
  }

  async function login(email: string, password: string): Promise<void> {
    await api.login(email, password) // a resposta grava os cookies
    try {
      user.value = await api.me()
    } catch (error) {
      await logout()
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

  /** Encerra a sessão: a API revoga o refresh token e apaga os cookies. */
  async function logout(): Promise<void> {
    user.value = null
    await api.logout().catch(() => undefined)
  }

  return { user, isLoggedIn, isAdmin, canOrganize, init, setUser, login, signUp, logout }
})
