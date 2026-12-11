<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { api, type AdminReport } from '@/api'
import AdminNav from '@/components/AdminNav.vue'
import ErrorMessage from '@/components/ErrorMessage.vue'
import Pager from '@/components/Pager.vue'
import { confirmDialog } from '@/lib/confirm'
import { formatDateTime } from '@/lib/format'

const LIMIT = 10
const reports = ref<AdminReport[]>([])
const total = ref(0)
const offset = ref(0)
const status = ref('aberta')
const loading = ref(true)
const error = ref('')

const reasonLabel: Record<string, string> = {
  enganoso: 'Enganoso',
  ilegal: 'Ilegal',
  ofensivo: 'Ofensivo',
  spam: 'Spam',
  outro: 'Outro',
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    const page = await api.adminReports({ status: status.value, limit: LIMIT, offset: offset.value })
    reports.value = page.items
    total.value = page.total
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Erro ao carregar denúncias'
  } finally {
    loading.value = false
  }
}

function changeStatus() {
  offset.value = 0
  void load()
}

function go(next: number) {
  offset.value = next
  void load()
}

const selected = ref<number[]>([])

async function batch(action: 'dismiss' | 'remove_event') {
  if (selected.value.length === 0) return
  const ok = await confirmDialog({
    title: action === 'dismiss' ? 'Descartar denúncias' : 'Remover eventos',
    message:
      action === 'dismiss'
        ? `Descartar ${selected.value.length} denúncia(s) selecionada(s)?`
        : `Tirar do ar os eventos de ${selected.value.length} denúncia(s) selecionada(s)?`,
    confirmText: action === 'dismiss' ? 'Descartar' : 'Remover eventos',
    danger: action === 'remove_event',
  })
  if (!ok) return
  error.value = ''
  try {
    const result = await api.adminReportsBatch(selected.value, action)
    if (result.failed.length) error.value = `${result.failed.length} denúncia(s) não encontrada(s)`
    selected.value = []
    await load()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Não foi possível concluir'
  }
}

async function act(report: AdminReport, action: 'dismiss' | 'remove_event') {
  if (action === 'remove_event') {
    const ok = await confirmDialog({
      title: 'Remover evento',
      message: `Tirar "${report.event_title}" do ar? Todas as denúncias abertas dele serão marcadas como resolvidas. O organizador pode ser contatado pelo painel de usuários.`,
      confirmText: 'Remover evento',
      danger: true,
    })
    if (!ok) return
  }
  error.value = ''
  try {
    await api.adminReportAction(report.id, action)
    await load()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Não foi possível concluir'
  }
}

onMounted(load)
</script>

<template>
  <section>
    <h1 class="text-2xl font-extrabold text-heading">Denúncias</h1>
    <AdminNav class="mt-4" />

    <div class="card flex items-center gap-3 p-4">
      <label class="label !mb-0" for="rp-status">Mostrar</label>
      <select id="rp-status" v-model="status" class="input sm:max-w-56" @change="changeStatus">
        <option value="aberta">Abertas</option>
        <option value="resolvida">Resolvidas (evento removido)</option>
        <option value="descartada">Descartadas</option>
        <option value="todas">Todas</option>
      </select>
    </div>

    <ErrorMessage v-if="error" :message="error" class="mt-4" />
    <div v-if="loading" class="mt-6 space-y-3" aria-busy="true">
      <div v-for="n in 4" :key="n" class="h-16 animate-pulse rounded-2xl bg-sunken" />
    </div>
    <p v-else-if="reports.length === 0" class="mt-6 rounded-2xl border-2 border-dashed border-line-strong p-10 text-center text-ink-mute">
      Nenhuma denúncia por aqui.
    </p>
    <div v-if="selected.length" class="card mt-4 flex flex-wrap items-center gap-2 p-3">
      <span class="text-sm font-semibold">{{ selected.length }} selecionada(s)</span>
      <button class="btn-secondary" @click="batch('dismiss')">Descartar selecionadas</button>
      <button class="btn-danger" @click="batch('remove_event')">Remover eventos</button>
    </div>
    <ul v-if="!loading && reports.length" class="mt-4 space-y-3">
      <li v-for="r in reports" :key="r.id" class="card space-y-2 p-4">
        <label v-if="r.status === 'aberta'" class="flex items-center gap-2 text-xs text-ink-mute">
          <input v-model="selected" type="checkbox" :value="r.id" :aria-label="`Selecionar denúncia ${r.id}`" /> Selecionar
        </label>
        <div class="flex flex-wrap items-center gap-2">
          <span class="rounded-full bg-accent-400 px-2 py-0.5 text-xs font-bold text-slate-900">{{ reasonLabel[r.reason] }}</span>
          <span v-if="r.status !== 'aberta'" class="rounded-full bg-sunken px-2 py-0.5 text-xs font-semibold text-ink-soft capitalize">{{ r.status }}</span>
          <span v-if="r.open_for_event > 1" class="rounded-full bg-danger-bg px-2 py-0.5 text-xs font-semibold text-danger">
            {{ r.open_for_event }} denúncias abertas neste evento
          </span>
          <span v-if="!r.event_active" class="rounded-full bg-danger-bg px-2 py-0.5 text-xs font-semibold text-danger">Evento fora do ar</span>
        </div>
        <p class="font-bold text-heading">
          <RouterLink v-if="r.event_active" :to="{ name: 'event', params: { id: r.event_id } }" class="hover:underline">{{ r.event_title }}</RouterLink>
          <span v-else>{{ r.event_title }}</span>
        </p>
        <p class="text-sm text-ink-soft">
          Organizador: <RouterLink :to="{ name: 'admin-user', params: { id: r.owner_id } }" class="font-semibold hover:underline">{{ r.owner_name }}</RouterLink>
          · Denunciado por {{ r.reporter_name }} em {{ formatDateTime(r.created_at) }}
        </p>
        <p v-if="r.details" class="rounded-xl bg-sunken px-3 py-2 text-sm">{{ r.details }}</p>
        <div v-if="r.status === 'aberta'" class="flex flex-wrap gap-2 pt-1">
          <button class="btn-secondary" @click="act(r, 'dismiss')">Descartar</button>
          <button class="btn-danger" @click="act(r, 'remove_event')">Remover evento</button>
        </div>
      </li>
    </ul>
    <Pager :total="total" :limit="LIMIT" :offset="offset" @go="go" />
  </section>
</template>
