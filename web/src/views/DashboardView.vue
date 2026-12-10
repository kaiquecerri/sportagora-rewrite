<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { api, type Dashboard } from '@/api'
import ErrorMessage from '@/components/ErrorMessage.vue'
import { formatDateTime, formatMoney } from '@/lib/format'

const data = ref<Dashboard | null>(null)
const loading = ref(true)
const error = ref('')

onMounted(async () => {
  try {
    data.value = await api.myDashboard()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Erro ao carregar o painel'
  } finally {
    loading.value = false
  }
})

const maxDay = computed(() => Math.max(1, ...(data.value?.last_days.map((d) => d.count) ?? [1])))
const cards = computed(() =>
  data.value
    ? [
        { label: 'Eventos ativos', value: String(data.value.events) },
        { label: 'Inscrições confirmadas', value: String(data.value.confirmed) },
        { label: 'Presenças registradas', value: String(data.value.checked_in) },
        { label: 'Na lista de espera', value: String(data.value.waitlist) },
        { label: 'Receita', value: formatMoney(data.value.revenue) },
      ]
    : [],
)
const dayLabel = (iso: string) => iso.slice(8, 10) + '/' + iso.slice(5, 7)
</script>

<template>
  <section>
    <h1 class="text-2xl font-extrabold text-heading">Painel do organizador</h1>
    <ErrorMessage v-if="error" :message="error" class="mt-4" />
    <p v-else-if="loading" class="mt-6 text-ink-mute">Carregando…</p>
    <template v-else-if="data">
      <div class="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <div v-for="c in cards" :key="c.label" class="card p-4">
          <p class="text-sm text-ink-mute">{{ c.label }}</p>
          <p class="mt-1 text-2xl font-extrabold text-heading">{{ c.value }}</p>
        </div>
      </div>

      <div class="card mt-6 p-5">
        <h2 class="font-bold text-heading">Inscrições confirmadas nos últimos 14 dias</h2>
        <div class="mt-4 flex h-40 items-end gap-1.5" role="img" aria-label="Gráfico de inscrições por dia">
          <div v-for="d in data.last_days" :key="d.day" class="flex h-full flex-1 flex-col items-center justify-end gap-1">
            <span class="text-[10px] text-ink-mute">{{ d.count || '' }}</span>
            <div
              class="w-full rounded-t bg-brand"
              :style="{ height: `${(d.count / maxDay) * 100}%`, minHeight: d.count ? '4px' : '2px', opacity: d.count ? 1 : 0.25 }"
            />
            <span class="text-[10px] text-ink-mute">{{ dayLabel(d.day) }}</span>
          </div>
        </div>
      </div>

      <div class="card mt-6 overflow-x-auto p-5">
        <h2 class="font-bold text-heading">Por evento</h2>
        <p v-if="data.per_event.length === 0" class="mt-3 text-ink-mute">
          Você ainda não tem eventos ativos.
          <RouterLink :to="{ name: 'event-new' }" class="font-semibold text-heading underline">Criar evento</RouterLink>
        </p>
        <table v-else class="mt-3 w-full min-w-[640px] text-left text-sm">
          <thead class="text-ink-mute">
            <tr>
              <th class="py-2 pr-3 font-medium">Evento</th>
              <th class="px-3 font-medium">Vagas</th>
              <th class="px-3 font-medium">Confirmadas</th>
              <th class="px-3 font-medium">Pendentes</th>
              <th class="px-3 font-medium">Presenças</th>
              <th class="px-3 font-medium">Fila</th>
              <th class="pl-3 font-medium">Receita</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="e in data.per_event" :key="e.event_id" class="border-t border-line">
              <td class="py-2 pr-3">
                <RouterLink :to="{ name: 'event', params: { id: e.event_id } }" class="font-semibold hover:underline">{{ e.title }}</RouterLink>
                <p class="text-xs text-ink-mute">{{ formatDateTime(e.starts_at) }}</p>
              </td>
              <td class="px-3">{{ e.confirmed + e.pending }}/{{ e.capacity }}</td>
              <td class="px-3">{{ e.confirmed }}</td>
              <td class="px-3">{{ e.pending }}</td>
              <td class="px-3">{{ e.checked_in }}</td>
              <td class="px-3">{{ e.waitlist }}</td>
              <td class="pl-3">{{ formatMoney(e.revenue) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>
  </section>
</template>
