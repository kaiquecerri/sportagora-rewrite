<script setup lang="ts">
import { tt } from '@/lib/i18n'
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { api, type Dashboard, type MyPayouts } from '@/api'
import ErrorMessage from '@/components/ErrorMessage.vue'
import { formatDateTime, formatMoney } from '@/lib/format'

const data = ref<Dashboard | null>(null)
const payouts = ref<MyPayouts | null>(null)
const pix = ref('')
const pixMsg = ref('')
const statusLabel: Record<string, string> = {
  aguardando: tt('Aguardando liberação'),
  a_pagar: tt('A receber'),
  quitado: tt('Quitado'),
  acerto: tt('Acerto no próximo repasse'),
}

async function savePix() {
  pixMsg.value = ''
  try {
    await api.setPix(pix.value.trim() || null)
    pixMsg.value = tt('Chave Pix salva.')
  } catch (e) {
    pixMsg.value = e instanceof Error ? e.message : tt('Não foi possível salvar a chave')
  }
}
const loading = ref(true)
const error = ref('')

onMounted(async () => {
  try {
    ;[data.value, payouts.value] = await Promise.all([api.myDashboard(), api.myPayouts()])
    pix.value = payouts.value.pix_key ?? ''
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Erro ao carregar o painel')
  } finally {
    loading.value = false
  }
})

const maxDay = computed(() => Math.max(1, ...(data.value?.last_days.map((d) => d.count) ?? [1])))
const cards = computed(() =>
  data.value
    ? [
        { label: tt('Eventos ativos'), value: String(data.value.events) },
        { label: tt('Inscrições confirmadas'), value: String(data.value.confirmed) },
        { label: tt('Presenças registradas'), value: String(data.value.checked_in) },
        { label: tt('Na lista de espera'), value: String(data.value.waitlist) },
        { label: tt('Receita'), value: brl(data.value.revenue) },
      ]
    : [],
)
// Primeiros passos: mostra o quanto já foi feito (efeito de progresso) e o que falta.
const steps = computed(() => {
  if (!data.value) return []
  return [
    { label: tt('Criar o primeiro evento'), done: data.value.events > 0, to: { name: 'event-new' } },
    { label: tt('Adicionar um ingresso'), done: data.value.per_event.some((e) => e.capacity > 0), to: { name: 'my-events' } },
    { label: tt('Cadastrar a chave Pix para receber'), done: !!payouts.value?.pix_key, to: null },
    { label: tt('Receber a primeira inscrição'), done: data.value.confirmed > 0, to: null },
  ]
})
const stepsDone = computed(() => steps.value.filter((s) => s.done).length)
const brl = (v: number | string) => Number(v).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
type SortKey = 'starts_at' | 'capacity' | 'confirmed' | 'pending' | 'checked_in' | 'waitlist' | 'revenue'
const sortKey = ref<SortKey>('starts_at')
const sortAsc = ref(true)
function sortBy(k: SortKey) {
  if (sortKey.value === k) sortAsc.value = !sortAsc.value
  else {
    sortKey.value = k
    sortAsc.value = k === 'starts_at'
  }
}
const sortedEvents = computed(() => {
  const list = [...(data.value?.per_event ?? [])]
  const k = sortKey.value
  const val = (e: (typeof list)[number]) => (k === 'starts_at' ? new Date(e.starts_at).getTime() : Number(e[k]))
  list.sort((a, b) => (val(a) - val(b)) * (sortAsc.value ? 1 : -1))
  return list
})
const arrow = (k: SortKey) => (sortKey.value === k ? (sortAsc.value ? ' ↑' : ' ↓') : '')
const hasSales = computed(() => (data.value?.last_days.some((d) => d.count > 0)) ?? false)
const dayLabel = (iso: string) => iso.slice(8, 10) + '/' + iso.slice(5, 7)
</script>

<template>
  <section>
    <h1 class="text-2xl font-extrabold text-heading">{{ tt('Painel do organizador') }}</h1>
    <ErrorMessage v-if="error" :message="error" class="mt-4" />
    <div v-else-if="loading" class="mt-6 space-y-4" aria-busy="true">
      <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-5"><div v-for="n in 5" :key="n" class="h-20 animate-pulse rounded-2xl bg-sunken" /></div>
      <div class="h-48 animate-pulse rounded-2xl bg-sunken" />
    </div>
    <template v-else-if="data">
      <div v-if="stepsDone < steps.length" class="card mt-6 border-l-8 border-accent-400 p-5">
        <div class="flex items-center justify-between gap-3">
          <h2 class="font-bold text-heading">{{ tt('Primeiros passos') }}</h2>
          <span class="text-sm font-semibold text-ink-soft">{{ tt('{done} de {total}', { done: stepsDone, total: steps.length }) }}</span>
        </div>
        <div class="mt-2 h-2 overflow-hidden rounded-full bg-sunken" role="progressbar" :aria-label="tt('Primeiros passos concluídos')" :aria-valuenow="stepsDone" aria-valuemin="0" :aria-valuemax="steps.length">
          <div class="h-full rounded-full bg-accent-400 transition-all" :style="{ width: `${(stepsDone / steps.length) * 100}%` }" />
        </div>
        <ul class="mt-3 grid gap-1 text-sm sm:grid-cols-2">
          <li v-for="s in steps" :key="s.label" class="flex items-center gap-2" :class="s.done ? 'text-ink-mute line-through' : 'text-ink'">
            <span aria-hidden="true">{{ s.done ? '✓' : '○' }}</span>
            <RouterLink v-if="!s.done && s.to" :to="s.to" class="font-semibold text-heading hover:underline">{{ s.label }}</RouterLink>
            <span v-else>{{ s.label }}</span>
          </li>
        </ul>
      </div>

      <div class="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <div v-for="c in cards" :key="c.label" class="card p-4">
          <p class="text-sm text-ink-mute">{{ c.label }}</p>
          <p class="mt-1 text-2xl font-extrabold text-heading">{{ c.value }}</p>
        </div>
      </div>

      <div class="card mt-6 p-5">
        <h2 class="font-bold text-heading">{{ tt('Inscrições confirmadas nos últimos 14 dias') }}</h2>
        <p v-if="!hasSales" class="mt-3 rounded-xl bg-sunken p-6 text-center text-sm text-ink-mute">
          {{ tt('Ainda sem inscrições neste período. Divulgue o link do evento para começar a vender.') }}
        </p>
        <div v-else class="mt-4 flex h-40 items-end gap-1.5" role="img" :aria-label="tt('Gráfico de inscrições por dia')">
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

      <div v-if="payouts" class="card mt-6 space-y-4 p-5">
        <h2 class="font-bold text-heading">{{ tt('Repasses') }}</h2>
        <p class="text-sm text-ink-soft">
          {{ tt('Os pagamentos caem na conta da plataforma e são repassados a você por Pix {days} dias depois do evento', { days: payouts.hold_days }) }}<template v-if="Number(payouts.platform_fee_percent) > 0">{{ tt(', descontada a comissão da plataforma de {pct}%', { pct: payouts.platform_fee_percent }) }}</template><template v-if="Number(payouts.gateway_fee_percent) > 0">{{ Number(payouts.platform_fee_percent) > 0 ? tt(' e') : tt(', descontada') }} {{ tt('a taxa do Mercado Pago de {pct}%', { pct: payouts.gateway_fee_percent }) }}</template>.
        </p>
        <form class="flex flex-wrap items-end gap-2" @submit.prevent="savePix">
          <div class="min-w-64 flex-1">
            <label class="label" for="pix">{{ tt('Sua chave Pix (CPF/CNPJ, e-mail, telefone ou aleatória)') }}</label>
            <input id="pix" v-model="pix" class="input" maxlength="140" autocomplete="off" />
          </div>
          <button class="btn-primary">{{ tt('Salvar chave') }}</button>
        </form>
        <p v-if="pixMsg" role="status" class="text-sm text-ink-soft">{{ pixMsg }}</p>
        <p v-if="!payouts.pix_key" class="text-sm text-amber-700 dark:text-amber-300">{{ tt('Cadastre a chave para receber os repasses.') }}</p>
        <div v-if="payouts.events.length" class="overflow-x-auto">
          <table class="w-full min-w-[640px] text-left text-sm">
            <thead class="text-ink-mute">
              <tr>
                <th class="py-2 pr-3 font-medium">{{ tt('Evento') }}</th>
                <th class="px-3 font-medium">{{ tt('Arrecadado') }}</th>
                <th class="px-3 font-medium">{{ tt('Comissão') }}</th>
                <th class="px-3 font-medium">{{ tt('Taxa MP') }}</th>
                <th class="px-3 font-medium">{{ tt('Já recebido') }}</th>
                <th class="px-3 font-medium">{{ tt('A receber') }}</th>
                <th class="pl-3 font-medium">{{ tt('Situação') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="e in payouts.events" :key="e.event_id" class="border-t border-line">
                <td class="py-2 pr-3 font-semibold">{{ e.title }}</td>
                <td class="px-3">{{ formatMoney(e.gross) }}</td>
                <td class="px-3">{{ formatMoney(e.platform_fee) }}</td>
                <td class="px-3">{{ formatMoney(e.gateway_fee) }}</td>
                <td class="px-3">{{ formatMoney(e.paid) }}</td>
                <td class="px-3 font-semibold">{{ formatMoney(e.balance) }}</td>
                <td class="pl-3">
                  {{ tt(statusLabel[e.status] ?? "") }}
                  <span v-if="e.status === 'aguardando'" class="block text-xs text-ink-mute">{{ tt('liberado em {date}', { date: formatDateTime(e.available_at) }) }}</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-else class="text-sm text-ink-mute">{{ tt('Ainda não há vendas pagas nos seus eventos.') }}</p>
        <ul v-if="payouts.payouts.length" class="space-y-1 border-t border-line pt-3 text-sm">
          <li v-for="p in payouts.payouts" :key="p.id">{{ formatDateTime(p.created_at) }} · <strong>{{ formatMoney(p.amount) }}</strong> {{ tt('recebido · {title}', { title: p.event_title }) }}</li>
        </ul>
      </div>

      <div class="card mt-6 overflow-x-auto p-5">
        <h2 class="font-bold text-heading">{{ tt('Por evento') }}</h2>
        <p v-if="data.per_event.length === 0" class="mt-3 text-ink-mute">
          {{ tt('Você ainda não tem eventos ativos.') }}
          <RouterLink :to="{ name: 'event-new' }" class="font-semibold text-heading underline">{{ tt('Criar evento') }}</RouterLink>
        </p>
        <table v-else class="mt-3 w-full min-w-[640px] text-left text-sm">
          <thead class="text-ink-mute">
            <tr>
              <th class="py-2 pr-3 font-medium" :aria-sort="sortKey === 'starts_at' ? (sortAsc ? 'ascending' : 'descending') : 'none'"><button type="button" class="font-medium hover:text-heading" @click="sortBy('starts_at')">{{ tt('Evento') }}{{ arrow('starts_at') }}</button></th>
              <th class="px-3 font-medium"><button type="button" class="font-medium hover:text-heading" @click="sortBy('capacity')">{{ tt('Vagas') }}{{ arrow('capacity') }}</button></th>
              <th class="px-3 font-medium"><button type="button" class="font-medium hover:text-heading" @click="sortBy('confirmed')">{{ tt('Confirmadas') }}{{ arrow('confirmed') }}</button></th>
              <th class="px-3 font-medium"><button type="button" class="font-medium hover:text-heading" @click="sortBy('pending')">{{ tt('Pendentes') }}{{ arrow('pending') }}</button></th>
              <th class="px-3 font-medium"><button type="button" class="font-medium hover:text-heading" @click="sortBy('checked_in')">{{ tt('Presenças') }}{{ arrow('checked_in') }}</button></th>
              <th class="px-3 font-medium"><button type="button" class="font-medium hover:text-heading" @click="sortBy('waitlist')">{{ tt('Fila') }}{{ arrow('waitlist') }}</button></th>
              <th class="pl-3 font-medium"><button type="button" class="font-medium hover:text-heading" @click="sortBy('revenue')">{{ tt('Receita') }}{{ arrow('revenue') }}</button></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="e in sortedEvents" :key="e.event_id" class="border-t border-line">
              <td class="py-2 pr-3">
                <RouterLink :to="{ name: 'event', params: { id: e.event_id } }" class="font-semibold hover:underline">{{ e.title }}</RouterLink>
                <p class="text-xs text-ink-mute">{{ formatDateTime(e.starts_at) }}</p>
                <RouterLink :to="{ name: 'event-checkin', params: { id: e.event_id } }" class="text-xs font-semibold text-heading hover:underline">{{ tt('Portaria →') }}</RouterLink>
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
