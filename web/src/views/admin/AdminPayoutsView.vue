<script setup lang="ts">
import { tt } from '@/lib/i18n'
import { onMounted, reactive, ref } from 'vue'
import { api, type AdminBalance, type PayoutRead } from '@/api'
import AdminNav from '@/components/AdminNav.vue'
import ErrorMessage from '@/components/ErrorMessage.vue'
import Pager from '@/components/Pager.vue'
import { confirmDialog } from '@/lib/confirm'
import { formatDateTime, formatMoney } from '@/lib/format'

const LIMIT = 10
const rows = ref<AdminBalance[]>([])
const total = ref(0)
const offset = ref(0)
const histTotal = ref(0)
const histOffset = ref(0)
const history = ref<PayoutRead[]>([])
const status = ref('a_pagar')
const loading = ref(true)
const error = ref('')
const notice = ref('')
const form = reactive<Record<number, { amount: string; note: string }>>({})
const fieldOf = (id: number) => (form[id] ??= { amount: '', note: '' })
const copied = ref<number | null>(null)

const statusLabel: Record<string, string> = {
  aguardando: tt('Aguardando liberação'),
  a_pagar: tt('A pagar'),
  quitado: tt('Quitado'),
  acerto: tt('Acerto (pagou a maior)'),
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    const [bal, hist] = await Promise.all([
      api.adminPayouts(status.value || undefined, LIMIT, offset.value),
      api.adminPayoutHistory(LIMIT, histOffset.value),
    ])
    rows.value = bal.items
    total.value = bal.total
    history.value = hist.items
    histTotal.value = hist.total
    for (const r of rows.value) form[r.event_id] ??= { amount: Number(r.balance) > 0 ? r.balance : '', note: '' }
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Erro ao carregar os repasses')
  } finally {
    loading.value = false
  }
}

async function copyPix(r: AdminBalance) {
  if (!r.pix_key) return
  await navigator.clipboard?.writeText(r.pix_key).catch(() => undefined)
  copied.value = r.event_id
  setTimeout(() => (copied.value = null), 2000)
}

async function register(r: AdminBalance) {
  const f = fieldOf(r.event_id)
  const ok = await confirmDialog({
    title: tt('Registrar repasse'),
    message: tt('Confirma que você JÁ enviou {amount} por Pix a {name} ({title})? O site só registra, não movimenta dinheiro.', { amount: formatMoney(f.amount), name: r.organizer_name, title: r.title }),
    confirmText: 'Registrar',
  })
  if (!ok) return
  error.value = ''
  notice.value = ''
  try {
    await api.registerPayout({ event_id: r.event_id, amount: f.amount, note: f.note || null })
    delete form[r.event_id]
    notice.value = tt('Repasse registrado e organizador avisado.')
    await load()
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Não foi possível registrar o repasse')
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

function goHistory(next: number) {
  histOffset.value = next
  void load()
}

onMounted(load)
</script>

<template>
  <section>
    <AdminNav />
    <div class="flex flex-wrap items-center justify-between gap-3">
      <h1 class="text-2xl font-extrabold text-heading">{{ tt('Repasses') }}</h1>
      <select v-model="status" class="input !w-auto" :aria-label="tt('Filtrar por situação')" @change="changeStatus">
        <option value="a_pagar">{{ tt('A pagar') }}</option>
        <option value="aguardando">{{ tt('Aguardando liberação') }}</option>
        <option value="acerto">{{ tt('Acerto pendente') }}</option>
        <option value="quitado">{{ tt('Quitados') }}</option>
        <option value="">{{ tt('Todos') }}</option>
      </select>
    </div>
    <p class="mt-2 text-sm text-ink-soft">
      {{ tt('Faça o Pix pelo seu banco ou pelo Mercado Pago e depois registre aqui. O saldo já desconta estornos e a comissão da plataforma.') }}
    </p>
    <ErrorMessage v-if="error" :message="error" class="mt-4" />
    <p v-if="notice" role="status" class="mt-4 rounded-xl bg-brand-soft px-4 py-3 text-sm font-medium text-heading">{{ notice }}</p>
    <div v-if="loading" class="mt-6 space-y-3" aria-busy="true">
      <div v-for="n in 4" :key="n" class="h-16 animate-pulse rounded-2xl bg-sunken" />
    </div>
    <p v-else-if="rows.length === 0" class="mt-6 rounded-2xl border-2 border-dashed border-line-strong p-10 text-center text-ink-mute">{{ tt('Nada nesta situação.') }}</p>

    <ul v-else class="mt-6 space-y-3">
      <li v-for="r in rows" :key="r.event_id" class="card space-y-3 p-4">
        <div class="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p class="font-semibold">{{ r.title }}</p>
            <p class="text-sm text-ink-mute">{{ tt('{name} · terminou em {date}', { name: r.organizer_name, date: formatDateTime(r.ends_at) }) }}</p>
          </div>
          <span class="rounded-full bg-sunken px-3 py-1 text-xs font-semibold text-ink-soft">{{ tt(statusLabel[r.status] ?? "") }}</span>
        </div>
        <dl class="grid grid-cols-2 gap-2 text-sm sm:grid-cols-5">
          <div><dt class="text-ink-mute">{{ tt('Arrecadado') }}</dt><dd class="font-semibold">{{ formatMoney(r.gross) }}</dd></div>
          <div><dt class="text-ink-mute">{{ tt('Comissão + taxa MP') }}</dt><dd class="font-semibold" :title="tt('Comissão {a} + taxa do Mercado Pago {b}', { a: formatMoney(r.platform_fee), b: formatMoney(r.gateway_fee) })">{{ formatMoney(r.fee) }}</dd></div>
          <div><dt class="text-ink-mute">{{ tt('Já repassado') }}</dt><dd class="font-semibold">{{ formatMoney(r.paid) }}</dd></div>
          <div><dt class="text-ink-mute">{{ tt('Saldo') }}</dt><dd class="font-bold" :class="Number(r.balance) < 0 ? 'text-red-600' : ''">{{ formatMoney(r.balance) }}</dd></div>
          <div><dt class="text-ink-mute">{{ tt('Liberado em') }}</dt><dd class="font-semibold">{{ formatDateTime(r.available_at) }}</dd></div>
        </dl>
        <p class="text-sm">
          {{ tt('Chave Pix:') }}
          <template v-if="r.pix_key">
            <code class="rounded bg-sunken px-2 py-0.5">{{ r.pix_key }}</code>
            <button type="button" class="ml-2 underline text-ink-soft" @click="copyPix(r)">{{ copied === r.event_id ? tt('Copiada!') : tt('Copiar') }}</button>
          </template>
          <span v-else class="text-amber-700 dark:text-amber-300">{{ tt('o organizador ainda não cadastrou (peça por e-mail: {name})', { name: r.organizer_name }) }}</span>
        </p>
        <form v-if="r.status === 'a_pagar'" class="grid gap-2 sm:grid-cols-4" @submit.prevent="register(r)">
          <input v-model="fieldOf(r.event_id).amount" class="input" type="number" min="0.01" step="0.01" :max="r.balance" required :aria-label="tt('Valor repassado (R$)')" />
          <input v-model="fieldOf(r.event_id).note" class="input sm:col-span-2" maxlength="200" :placeholder="tt('Comprovante / id da transação (opcional)')" :aria-label="tt('Observação')" />
          <button class="btn-primary">{{ tt('Registrar repasse feito') }}</button>
        </form>
        <p v-else-if="r.status === 'acerto'" class="text-sm text-red-700">
          {{ tt('Foi repassado {amount} a mais (estorno depois do repasse). Desconte do próximo repasse deste organizador.', { amount: formatMoney(Math.abs(Number(r.balance))) }) }}
        </p>
      </li>
    </ul>
    <Pager :total="total" :limit="LIMIT" :offset="offset" @go="go" />

    <h2 class="mt-10 text-lg font-bold text-heading">{{ tt('Últimos repasses registrados') }}</h2>
    <p v-if="history.length === 0" class="mt-2 text-ink-mute">{{ tt('Nenhum ainda.') }}</p>
    <ul v-else class="mt-2 space-y-1 text-sm">
      <li v-for="h in history" :key="h.id">
        {{ formatDateTime(h.created_at) }} · <strong>{{ formatMoney(h.amount) }}</strong> · {{ h.event_title }}<span v-if="h.note" class="text-ink-mute"> · {{ h.note }}</span>
      </li>
    </ul>
    <Pager :total="histTotal" :limit="LIMIT" :offset="histOffset" @go="goHistory" />
  </section>
</template>
