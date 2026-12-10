<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api, type AppNotification } from '@/api'
import ErrorMessage from '@/components/ErrorMessage.vue'
import { formatDateTime } from '@/lib/format'
import { useNotificationsStore } from '@/stores/notifications'

const router = useRouter()
const store = useNotificationsStore()
const items = ref<AppNotification[]>([])
const loading = ref(true)
const error = ref('')

async function load() {
  try {
    const data = await api.notifications()
    items.value = data.items
    store.unread = data.unread
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Erro ao carregar as notificações'
  } finally {
    loading.value = false
  }
}

async function open(n: AppNotification) {
  if (!n.read_at) {
    await api.markNotificationRead(n.id).catch(() => undefined)
    n.read_at = new Date().toISOString()
    store.unread = Math.max(0, store.unread - 1)
  }
  if (n.link) await router.push(n.link)
}

async function readAll() {
  await api.markAllNotificationsRead().catch(() => undefined)
  await load()
}

onMounted(load)
</script>

<template>
  <section class="mx-auto max-w-2xl">
    <div class="flex items-center justify-between gap-3">
      <h1 class="text-2xl font-extrabold text-heading">Notificações</h1>
      <button v-if="store.unread" class="btn-secondary" @click="readAll">Marcar todas como lidas</button>
    </div>
    <ErrorMessage v-if="error" :message="error" class="mt-4" />
    <div v-if="loading" class="mt-4 space-y-3" aria-busy="true">
      <div v-for="n in 4" :key="n" class="h-20 animate-pulse rounded-2xl bg-sunken" />
    </div>
    <p v-else-if="items.length === 0 && !error" class="mt-6 rounded-2xl border-2 border-dashed border-line-strong p-10 text-center text-ink-mute">
      Nada por aqui ainda. Avisos de inscrição, pagamento e eventos aparecem nesta página.
    </p>
    <ul v-else class="mt-4 space-y-3">
      <li v-for="n in items" :key="n.id">
        <button
          type="button"
          class="card w-full p-4 text-left transition hover:brightness-105"
          :class="n.read_at ? 'opacity-75' : 'border-l-4 !border-l-accent-400'"
          @click="open(n)"
        >
          <p class="font-bold text-heading">{{ n.title }}</p>
          <p class="mt-1 text-sm text-ink-soft">{{ n.body }}</p>
          <p class="mt-2 flex items-center justify-between text-xs text-ink-mute">
            <span>{{ formatDateTime(n.created_at) }}</span>
            <span v-if="n.link" class="font-semibold text-heading">Abrir →</span>
          </p>
        </button>
      </li>
    </ul>
  </section>
</template>
