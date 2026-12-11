<script setup lang="ts">
import { tt } from '@/lib/i18n'
import Pager from '@/components/Pager.vue'
import { usePaged } from '@/lib/paged'
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api, type AppNotification } from '@/api'
import ErrorMessage from '@/components/ErrorMessage.vue'
import { formatDateTime } from '@/lib/format'
import { disablePush, enablePush, isPushOn, pushSupported } from '@/lib/push'
import { useNotificationsStore } from '@/stores/notifications'

const router = useRouter()
const store = useNotificationsStore()
const items = ref<AppNotification[]>([])
const { visible: itemsPage, offset: pageOffset, total: pageTotal, go: goPage } = usePaged(items, 20)
const loading = ref(true)
const error = ref('')

async function load() {
  try {
    const data = await api.notifications()
    items.value = data.items
    store.unread = data.unread
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Erro ao carregar as notificações')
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

// Agrupa por dia e junta avisos idênticos e seguidos ("Inscrição confirmada ×3").
const dayTitle = (iso: string) => {
  const d = new Date(iso)
  const today = new Date()
  const yesterday = new Date(Date.now() - 86_400_000)
  if (d.toDateString() === today.toDateString()) return 'Hoje'
  if (d.toDateString() === yesterday.toDateString()) return 'Ontem'
  return d.toLocaleDateString('pt-BR', { day: 'numeric', month: 'long', year: 'numeric' })
}
const groups = computed(() => {
  const out: { day: string; items: (AppNotification & { count: number })[] }[] = []
  for (const n of itemsPage.value) {
    const day = dayTitle(n.created_at)
    let g = out[out.length - 1]
    if (!g || g.day !== day) out.push((g = { day, items: [] }))
    const last = g.items[g.items.length - 1]
    if (last && last.title === n.title && last.body === n.body && !!last.read_at === !!n.read_at) last.count++
    else g.items.push({ ...n, count: 1 })
  }
  return out
})

// ---------- push no aparelho (só aparece se o servidor tiver o push ligado) ----------
const pushAvailable = ref(false)
const pushOn = ref(false)
const pushBusy = ref(false)

async function loadPush() {
  if (!pushSupported()) return
  try {
    await api.pushConfig()
    pushAvailable.value = true
    pushOn.value = await isPushOn()
  } catch {
    pushAvailable.value = false
  }
}

async function togglePush() {
  pushBusy.value = true
  error.value = ''
  try {
    if (pushOn.value) await disablePush()
    else await enablePush()
    pushOn.value = await isPushOn()
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Não foi possível alterar as notificações do aparelho')
  } finally {
    pushBusy.value = false
  }
}

onMounted(() => {
  void load()
  void loadPush()
})
</script>

<template>
  <section class="mx-auto max-w-2xl">
    <div class="flex items-center justify-between gap-3">
      <h1 class="text-2xl font-extrabold text-heading">{{ tt('Notificações') }}</h1>
      <button v-if="store.unread" class="btn-secondary" @click="readAll">{{ tt('Marcar todas como lidas') }}</button>
    </div>
    <div v-if="pushAvailable" class="card mt-4 flex flex-wrap items-center justify-between gap-3 p-3 text-sm">
      <span>{{ pushOn ? tt('Este aparelho recebe avisos mesmo com o site fechado.') : tt('Receba os avisos no aparelho, mesmo com o site fechado.') }}</span>
      <button type="button" class="btn-secondary" :disabled="pushBusy" @click="togglePush">
        {{ pushOn ? tt('Desativar neste aparelho') : tt('Ativar neste aparelho') }}
      </button>
    </div>
    <ErrorMessage v-if="error" :message="error" class="mt-4" />
    <div v-if="loading" class="mt-4 space-y-3" aria-busy="true">
      <div v-for="n in 4" :key="n" class="h-20 animate-pulse rounded-2xl bg-sunken" />
    </div>
    <p v-else-if="items.length === 0 && !error" class="mt-6 rounded-2xl border-2 border-dashed border-line-strong p-10 text-center text-ink-mute">
      {{ tt('Nada por aqui ainda. Avisos de inscrição, pagamento e eventos aparecem nesta página.') }}
    </p>
    <div v-else class="mt-4 space-y-6">
     <section v-for="g in groups" :key="g.day">
      <h2 class="mb-2 text-sm font-extrabold uppercase tracking-wide text-ink-mute">{{ g.day }}</h2>
      <ul class="space-y-3">
      <li v-for="n in g.items" :key="n.id">
        <button
          type="button"
          class="card w-full p-4 text-left transition hover:brightness-105"
          :class="n.read_at ? 'opacity-75' : 'border-l-4 !border-l-accent-400'"
          @click="open(n)"
        >
          <p class="font-bold text-heading">
            {{ tt(n.title) }}
            <span v-if="n.count > 1" class="ml-1 rounded-full bg-sunken px-2 py-0.5 text-xs font-semibold text-ink-soft">×{{ n.count }}</span>
          </p>
          <p class="mt-1 text-sm text-ink-soft">{{ tt(n.body) }}</p>
          <p class="mt-2 flex items-center justify-between text-xs text-ink-mute">
            <span>{{ formatDateTime(n.created_at) }}</span>
            <span v-if="n.link" class="font-semibold text-heading">{{ tt('Abrir →') }}</span>
          </p>
        </button>
      </li>
      </ul>
     </section>
    </div>
    <Pager :total="pageTotal" :limit="20" :offset="pageOffset" @go="goPage" />
  </section>
</template>
