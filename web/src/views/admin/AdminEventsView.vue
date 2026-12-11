<script setup lang="ts">
import { tt } from '@/lib/i18n'
import { onMounted, reactive, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { api, type AdminEvent, type Sport } from '@/api'
import AdminNav from '@/components/AdminNav.vue'
import ErrorMessage from '@/components/ErrorMessage.vue'
import Pager from '@/components/Pager.vue'
import { confirmDialog } from '@/lib/confirm'
import { formatDateTime } from '@/lib/format'

const LIMIT = 10
const events = ref<AdminEvent[]>([])
const sports = ref<Sport[]>([])
const total = ref(0)
const offset = ref(0)
const loading = ref(true)
const error = ref('')
const filters = reactive({ q: '', sport_id: '' as number | '', state: 'all' as 'all' | 'active' | 'inactive' })

async function load() {
  loading.value = true
  error.value = ''
  try {
    const page = await api.adminEvents({ ...filters, limit: LIMIT, offset: offset.value })
    events.value = page.items
    total.value = page.total
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Erro ao carregar eventos')
  } finally {
    loading.value = false
  }
}

function search() {
  offset.value = 0
  void load()
}

function go(next: number) {
  offset.value = next
  void load()
}

async function remove(event: AdminEvent) {
  const ok = await confirmDialog({
    title: tt('Apagar evento'),
    message: tt('Apagar "{title}"? Ele sai do site, mas as inscrições ficam guardadas e você pode reativá-lo depois.', { title: event.title }),
    confirmText: tt('Apagar'),
    danger: true,
  })
  if (!ok) return
  try {
    await api.deleteEvent(event.id)
    await load()
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Não foi possível apagar')
  }
}

async function restore(event: AdminEvent) {
  try {
    await api.adminRestoreEvent(event.id)
    await load()
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Não foi possível reativar')
  }
}

onMounted(async () => {
  sports.value = await api.listSports().catch(() => [])
  await load()
})
</script>

<template>
  <section>
    <h1 class="text-2xl font-extrabold text-heading">{{ tt('Eventos') }}</h1>
    <AdminNav class="mt-4" />

    <form class="card grid gap-3 p-4 sm:grid-cols-[1fr_auto_auto_auto]" @submit.prevent="search">
      <input v-model="filters.q" class="input" type="search" :placeholder="tt('Nome do evento')" :aria-label="tt('Buscar evento')" maxlength="100" />
      <select v-model="filters.sport_id" class="input" :aria-label="tt('Esporte')">
        <option value="">{{ tt('Todos os esportes') }}</option>
        <option v-for="s in sports" :key="s.id" :value="s.id">{{ tt(s.name) }}</option>
      </select>
      <select v-model="filters.state" class="input" :aria-label="tt('Situação')">
        <option value="all">{{ tt('Ativos e apagados') }}</option>
        <option value="active">{{ tt('Só ativos') }}</option>
        <option value="inactive">{{ tt('Só apagados') }}</option>
      </select>
      <button class="btn-primary">{{ tt('Buscar') }}</button>
    </form>

    <ErrorMessage v-if="error" :message="error" class="mt-4" />
    <div v-if="loading" class="mt-6 space-y-3" aria-busy="true">
      <div v-for="n in 4" :key="n" class="h-16 animate-pulse rounded-2xl bg-sunken" />
    </div>
    <p v-else-if="events.length === 0" class="mt-6 rounded-2xl border-2 border-dashed border-line-strong p-10 text-center text-ink-mute">
      {{ tt('Nenhum evento encontrado.') }}
    </p>
    <ul v-else class="mt-4 space-y-3">
      <li v-for="e in events" :key="e.id" class="card flex flex-wrap items-center gap-3 p-4" :class="!e.active && 'border-dashed'">
        <div class="min-w-0 flex-1">
          <RouterLink v-if="e.active" :to="{ name: 'event', params: { id: e.id } }" class="block truncate font-bold text-heading hover:underline">{{ e.title }}</RouterLink>
          <p v-else class="truncate font-bold text-heading">{{ e.title }}</p>
          <p class="text-sm first-letter:uppercase text-ink-soft">
            {{ formatDateTime(e.starts_at) }} · {{ e.address.city }}/{{ e.address.uf }}
          </p>
          <p class="mt-1 flex flex-wrap gap-2 text-xs">
            <span class="rounded-full bg-accent-400 px-2 py-0.5 font-bold text-slate-900">{{ e.sport.name }}</span>
            <span v-if="!e.active" class="rounded-full bg-danger-bg px-2 py-0.5 font-semibold text-danger">{{ tt('Apagado') }}</span>
            <span class="text-ink-mute">{{ tt('por {name} · {n} ingressos vendidos', { name: e.owner.name, n: e.tickets_sold }) }}</span>
          </p>
        </div>
        <div class="flex gap-2">
          <template v-if="e.active">
            <RouterLink :to="{ name: 'event-edit', params: { id: e.id } }" class="btn-secondary">{{ tt('Editar') }}</RouterLink>
            <button class="btn-danger" @click="remove(e)">{{ tt('Apagar') }}</button>
          </template>
          <button v-else class="btn-secondary" @click="restore(e)">{{ tt('Reativar') }}</button>
        </div>
      </li>
    </ul>
    <Pager :total="total" :limit="LIMIT" :offset="offset" @go="go" />
  </section>
</template>
