<script setup lang="ts">
import { confirmDialog } from '@/lib/confirm'
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { api, type Registration, type RegistrationStatus, type WaitlistEntry } from '@/api'
import ErrorMessage from '@/components/ErrorMessage.vue'
import QrCode from '@/components/QrCode.vue'
import { formatDateTime, formatMoney } from '@/lib/format'

const registrations = ref<Registration[]>([])
const waitlist = ref<WaitlistEntry[]>([])
const loading = ref(true)
const error = ref('')
const actionError = ref('')
const openId = ref<number | null>(null)
const payingId = ref<number | null>(null)
const route = useRoute()
const router = useRouter()
const notice = ref('')

async function pay(registration: Registration) {
  payingId.value = registration.id
  actionError.value = ''
  try {
    const { checkout_url } = await api.startPayment(registration.id)
    window.location.href = checkout_url // página de pagamento do provedor
  } catch (e) {
    actionError.value = e instanceof Error ? e.message : 'Não foi possível iniciar o pagamento'
    payingId.value = null
  }
}

// ao voltar do checkout o Mercado Pago manda ?order_id=...: confirmamos direto com ele
async function confirmReturn() {
  if (!route.query.order_id && !route.query.payment_id) return
  const pending = registrations.value.find((r) => r.needs_payment)
  if (pending) {
    try {
      const updated = await api.syncPayment(pending.id)
      notice.value = updated.status === 'pago' ? 'Pagamento confirmado! Seu ingresso está abaixo.' : 'Pagamento ainda em análise. Atualizamos assim que o banco confirmar.'
      await load()
    } catch {
      notice.value = 'Não conseguimos confirmar agora. Se você pagou, o ingresso aparece aqui em instantes.'
    }
  }
  await router.replace({ name: 'my-registrations' })
}

const badge: Record<RegistrationStatus, string> = {
  pendente: 'bg-amber-100 text-amber-800',
  pago: 'bg-brand-soft text-heading',
  usado: 'bg-sunken text-ink-soft',
}

// com o QR aberto, confere a cada 5 s se a portaria já validou o ingresso
const POLL_MS = 5000
let poll: number | undefined

async function refreshQuietly() {
  try {
    const fresh = await api.myRegistrations()
    const was = registrations.value.find((r) => r.id === openId.value)
    const now = fresh.find((r) => r.id === openId.value)
    registrations.value = fresh
    if (was && now && was.status !== 'usado' && now.status === 'usado') {
      notice.value = 'Entrada confirmada na portaria. Bom evento!'
    }
  } catch {
    // sem rede por um instante: tenta de novo no próximo ciclo
  }
}

watch(openId, (id) => {
  window.clearInterval(poll)
  if (id !== null) poll = window.setInterval(refreshQuietly, POLL_MS)
})
onBeforeUnmount(() => window.clearInterval(poll))

async function leaveQueue(entry: WaitlistEntry) {
  try {
    await api.leaveWaitlist(entry.ticket_id)
    waitlist.value = waitlist.value.filter((w) => w.ticket_id !== entry.ticket_id)
  } catch (e) {
    actionError.value = e instanceof Error ? e.message : 'Não foi possível sair da lista de espera'
  }
}

async function load() {
  try {
    registrations.value = await api.myRegistrations()
    waitlist.value = await api.myWaitlist().catch(() => [])
    await confirmReturn()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Erro ao carregar seus ingressos'
  } finally {
    loading.value = false
  }
}

async function cancel(registration: Registration) {
  const ok = await confirmDialog({
    title: 'Cancelar inscrição',
    message: registration.status === 'pago' && registration.price_paid && Number(registration.price_paid) > 0
      ? `Cancelar a inscrição em "${registration.event_title}"? O valor pago será estornado.`
      : `Cancelar a inscrição em "${registration.event_title}"? A vaga volta a ficar disponível.`,
    confirmText: 'Cancelar inscrição',
    cancelText: 'Manter',
    danger: true,
  })
  if (!ok) return
  actionError.value = ''
  try {
    await api.cancelRegistration(registration.id)
    registrations.value = registrations.value.filter((r) => r.id !== registration.id)
  } catch (e) {
    actionError.value = e instanceof Error ? e.message : 'Não foi possível cancelar'
  }
}

onMounted(load)
</script>

<template>
  <section>
    <h1 class="text-2xl font-extrabold">Meus ingressos</h1>
    <ErrorMessage v-if="error" :message="error" class="mt-4" />
    <ErrorMessage v-if="actionError" :message="actionError" class="mt-4" />
    <p v-if="notice" role="status" class="mt-4 rounded-xl bg-brand-soft px-4 py-3 text-sm font-medium text-heading">{{ notice }}</p>
    <p v-if="loading" class="mt-4 text-ink-mute">Carregando…</p>

    <section v-if="waitlist.length" class="mt-6">
      <h2 class="text-lg font-bold text-heading">Lista de espera</h2>
      <p class="text-sm text-ink-soft">Quando abrir uma vaga, o primeiro da fila recebe o ingresso automaticamente e é avisado.</p>
      <ul class="mt-3 space-y-2">
        <li v-for="w in waitlist" :key="w.ticket_id" class="card flex flex-wrap items-center justify-between gap-3 p-4">
          <div>
            <RouterLink :to="{ name: 'event', params: { id: w.event_id } }" class="font-semibold hover:underline">{{ w.event_title }}</RouterLink>
            <p class="text-sm first-letter:uppercase text-ink-mute">{{ formatDateTime(w.event_starts_at) }} · {{ w.ticket_name }}</p>
          </div>
          <div class="flex items-center gap-3">
            <span class="rounded-full bg-sunken px-3 py-1 text-xs font-semibold text-ink-soft">{{ w.position }}º na fila</span>
            <button type="button" class="btn-secondary" @click="leaveQueue(w)">Sair da fila</button>
          </div>
        </li>
      </ul>
    </section>

    <p v-else-if="!error && registrations.length === 0" class="mt-6 rounded-xl border border-dashed border-line p-10 text-center text-ink-mute">
      Você ainda não tem inscrições.
      <RouterLink :to="{ name: 'home' }" class="font-semibold text-heading hover:underline">Ver eventos</RouterLink>
    </p>

    <ul v-else class="mt-6 space-y-3">
      <li v-for="r in registrations" :key="r.id" class="card flex flex-wrap items-center justify-between gap-3 p-4">
        <div>
          <RouterLink :to="{ name: 'event', params: { id: r.event_id } }" class="font-semibold hover:underline">
            {{ r.event_title }}
          </RouterLink>
          <p class="text-sm first-letter:uppercase text-ink-mute">{{ formatDateTime(r.event_starts_at) }} · {{ r.ticket_name }}</p>
          <p v-if="r.pay_until" class="text-xs text-amber-700">Reservado até {{ formatDateTime(r.pay_until) }}: pague para garantir a vaga.</p>
        </div>
        <div class="flex items-center gap-3">
          <span v-if="r.price_paid !== null" class="text-sm font-semibold">{{ formatMoney(r.price_paid) }}</span>
          <span class="rounded-full px-2.5 py-0.5 text-xs font-semibold capitalize" :class="badge[r.status]">
            {{ r.status }}
          </span>
          <button v-if="r.needs_payment" class="btn-primary" :disabled="payingId === r.id" @click="pay(r)">
            {{ payingId === r.id ? 'Abrindo…' : 'Pagar agora' }}
          </button>
          <button v-if="r.code && r.status === 'pago'" class="btn-primary" @click="openId = openId === r.id ? null : r.id">
            {{ openId === r.id ? 'Ocultar' : 'Ver ingresso' }}
          </button>
          <button v-if="r.status !== 'usado'" class="btn-danger" @click="cancel(r)">Cancelar</button>
        </div>
        <div v-if="r.status === 'usado' && openId === r.id" class="w-full border-t border-line pt-4 text-center">
          <p class="font-semibold text-heading">Ingresso utilizado: entrada confirmada na portaria.</p>
        </div>
        <div v-else-if="r.code && openId === r.id" class="flex w-full flex-col items-center gap-2 border-t border-line pt-4">
          <QrCode :value="r.code" />
          <p class="text-sm text-ink-soft">Mostre este QR code na portaria.</p>
          <p class="break-all text-center font-mono text-xs text-ink-mute">{{ r.code }}</p>
        </div>
      </li>
    </ul>
  </section>
</template>
