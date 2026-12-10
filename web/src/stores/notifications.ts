import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '@/api'

const EVERY_MS = 60_000

// Contador de avisos não lidos (o sino do cabeçalho). Consulta a API a cada minuto enquanto houver login.
export const useNotificationsStore = defineStore('notifications', () => {
  const unread = ref(0)
  let timer: number | undefined

  async function refresh(): Promise<void> {
    try {
      unread.value = (await api.notifications()).unread
    } catch {
      // sem rede ou sessão vencida: mantém o último número, sem barulho
    }
  }

  function start(): void {
    if (timer !== undefined) return
    void refresh()
    timer = window.setInterval(refresh, EVERY_MS)
  }

  function stop(): void {
    window.clearInterval(timer)
    timer = undefined
    unread.value = 0
  }

  return { unread, refresh, start, stop }
})
