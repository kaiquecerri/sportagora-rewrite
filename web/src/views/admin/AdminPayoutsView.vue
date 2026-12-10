<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { api, type AdminBalance, type PayoutRead } from '@/api'
import AdminNav from '@/components/AdminNav.vue'
import ErrorMessage from '@/components/ErrorMessage.vue'
import { confirmDialog } from '@/lib/confirm'
import { formatDateTime, formatMoney } from '@/lib/format'

const rows = ref<AdminBalance[]>([])
const history = ref<PayoutRead[]>([])
const status = ref('a_pagar')
const loading = ref(true)
const error = ref('')
const notice = ref('')
const form = reactive<Record<number, { amount: string; note: string }>>({})
const fieldOf = (id: number) => (form[id] ??= { amount: '', note: '' })
const copied = ref<number | null>(null)

const statusLabel: Record<string, string> = {
  aguardando: 'Aguardando liberação',
  a_pagar: 'A pagar',
  quitado: 'Quitado',
  acerto: 'Acerto (pagou a maior)',
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    ;[rows.value, history.value] = await Promise.all([api.adminPayouts(status.value || undefined), api.adminPayoutHistory()])
    for (const r of rows.value) form[r.event_id] ??= { amount: Number(r.balance) > 0 ? r.balance : '', note: '' }
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Erro ao carregar os repasses'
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
    title: 'Registrar repasse',
    message: `Confirma que você JÁ enviou ${formatMoney(f.amount)} por Pix a ${r.organizer_name} (${r.title})? O site só registra, não movimenta dinheiro.`,
    confirmText: 'Registrar',
  })
  if (!ok) return
  error.value = ''
  notice.value = ''
  try {
    await api.registerPayout({ event_id: r.event_id, amount: f.amount, note: f.note || null })
    delete form[r.event_id]
    notice.value = 'Repasse registrado e organizador avisado.'
    await load()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Não foi possível registrar o repasse'
  }
}

onMounted(load)
</script>

<template>
  <section>
    <AdminNav />
    <div class="flex flex-wrap items-center justify-between gap-3">
      <h1 class="text-2xl font-extrabold text-heading">Repasses</h1>
      <select v-model="status" class="input !w-auto" aria-label="Filtrar por situação" @change="load">
        <option value="a_pagar">A pagar</option>
        <option value="aguardando">Aguardando liberação</option>
        <option value="acerto">Acerto pendente</option>
        <option value="quitado">Quitados</option>
        <option value="">Todos</option>
      </select>
    </div>
    <p class="mt-2 text-sm text-ink-soft">
      Faça o Pix pelo seu banco ou pelo Mercado Pago e depois registre aqui. O saldo já desconta estornos e a comissão da plataforma.
    </p>
    <ErrorMessage v-if="error" :message="error" class="mt-4" />
    <p v-if="notice" role="status" class="mt-4 rounded-xl bg-brand-soft px-4 py-3 text-sm font-medium text-heading">{{ notice }}</p>
    <div v-if="loading" class="mt-6 space-y-3" aria-busy="true">
      <div v-for="n in 4" :key="n" class="h-16 animate-pulse rounded-2xl bg-sunken" />
    </div>
    <p v-else-if="rows.length === 0" class="mt-6 rounded-2xl border-2 border-dashed border-line-strong p-10 text-center text-ink-mute">Nada nesta situação.</p>

    <ul v-else class="mt-6 space-y-3">
      <li v-for="r in rows" :key="r.event_id" class="card space-y-3 p-4">
        <div class="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p class="font-semibold">{{ r.title }}</p>
            <p class="text-sm text-ink-mute">{{ r.organizer_name }} · terminou em {{ formatDateTime(r.ends_at) }}</p>
          </div>
          <span class="rounded-full bg-sunken px-3 py-1 text-xs font-semibold text-ink-soft">{{ statusLabel[r.status] }}</span>
        </div>
        <dl class="grid grid-cols-2 gap-2 text-sm sm:grid-cols-5">
          <div><dt class="text-ink-mute">Arrecadado</dt><dd class="font-semibold">{{ formatMoney(r.gross) }}</dd></div>
          <div><dt class="text-ink-mute">Comissão + taxa MP</dt><dd class="font-semibold" :title="`Comissão ${formatMoney(r.platform_fee)} + taxa do Mercado Pago ${formatMoney(r.gateway_fee)}`">{{ formatMoney(r.fee) }}</dd></div>
          <div><dt class="text-ink-mute">Já repassado</dt><dd class="font-semibold">{{ formatMoney(r.paid) }}</dd></div>
          <div><dt class="text-ink-mute">Saldo</dt><dd class="font-bold" :class="Number(r.balance) < 0 ? 'text-red-600' : ''">{{ formatMoney(r.balance) }}</dd></div>
          <div><dt class="text-ink-mute">Liberado em</dt><dd class="font-semibold">{{ formatDateTime(r.available_at) }}</dd></div>
        </dl>
        <p class="text-sm">
          Chave Pix:
          <template v-if="r.pix_key">
            <code class="rounded bg-sunken px-2 py-0.5">{{ r.pix_key }}</code>
            <button type="button" class="ml-2 underline text-ink-soft" @click="copyPix(r)">{{ copied === r.event_id ? 'Copiada!' : 'Copiar' }}</button>
          </template>
          <span v-else class="text-amber-700 dark:text-amber-300">o organizador ainda não cadastrou (peça por e-mail: {{ r.organizer_name }})</span>
        </p>
        <form v-if="r.status === 'a_pagar'" class="grid gap-2 sm:grid-cols-4" @submit.prevent="register(r)">
          <input v-model="fieldOf(r.event_id).amount" class="input" type="number" min="0.01" step="0.01" :max="r.balance" required aria-label="Valor repassado (R$)" />
          <input v-model="fieldOf(r.event_id).note" class="input sm:col-span-2" maxlength="200" placeholder="Comprovante / id da transação (opcional)" aria-label="Observação" />
          <button class="btn-primary">Registrar repasse feito</button>
        </form>
        <p v-else-if="r.status === 'acerto'" class="text-sm text-red-700">
          Foi repassado {{ formatMoney(Math.abs(Number(r.balance))) }} a mais (estorno depois do repasse). Desconte do próximo repasse deste organizador.
        </p>
      </li>
    </ul>

    <h2 class="mt-10 text-lg font-bold text-heading">Últimos repasses registrados</h2>
    <p v-if="history.length === 0" class="mt-2 text-ink-mute">Nenhum ainda.</p>
    <ul v-else class="mt-2 space-y-1 text-sm">
      <li v-for="h in history" :key="h.id">
        {{ formatDateTime(h.created_at) }} · <strong>{{ formatMoney(h.amount) }}</strong> · {{ h.event_title }}<span v-if="h.note" class="text-ink-mute"> · {{ h.note }}</span>
      </li>
    </ul>
  </section>
</template>
