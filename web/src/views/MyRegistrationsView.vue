<script setup lang="ts">
import { tt } from '@/lib/i18n'
import Pager from '@/components/Pager.vue'
import { usePaged } from '@/lib/paged'
import { confirmDialog } from '@/lib/confirm'
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { api, type Registration, type RegistrationStatus, type WaitlistEntry } from '@/api'
import ErrorMessage from '@/components/ErrorMessage.vue'
import QrCode from '@/components/QrCode.vue'
import { formatDateTime, formatMoney } from '@/lib/format'

const registrations = ref<Registration[]>([])
const { visible: registrationsPage, offset: pageOffset, total: pageTotal, go: goPage } = usePaged(registrations, 10)
const waitlist = ref<WaitlistEntry[]>([])
const loading = ref(true)
const error = ref('')
const actionError = ref('')
const openId = ref<number | null>(null)
const payingId = ref<number | null>(null)
const route = useRoute()
const router = useRouter()
const notice = ref('')

// ---------- transferir ingresso pago ----------
const transferOpen = ref<number | null>(null)
const transferEmail = ref('')
const transferBusy = ref(false)

async function transfer(registration: Registration) {
  transferBusy.value = true
  actionError.value = ''
  try {
    await api.transferRegistration(registration.id, transferEmail.value)
    notice.value = tt('Ingresso transferido para {email}.', { email: transferEmail.value })
    transferOpen.value = null
    transferEmail.value = ''
    registrations.value = await api.myRegistrations()
  } catch (e) {
    actionError.value = e instanceof Error ? e.message : tt('Não foi possível transferir o ingresso')
  } finally {
    transferBusy.value = false
  }
}

// ---------- cupom ----------
const couponOpen = ref<number | null>(null)
const couponCode = ref('')
const couponBusy = ref(false)

async function applyCoupon(registration: Registration) {
  couponBusy.value = true
  actionError.value = ''
  try {
    await api.applyCoupon(registration.id, couponCode.value)
    couponOpen.value = null
    couponCode.value = ''
    registrations.value = await api.myRegistrations()
  } catch (e) {
    actionError.value = e instanceof Error ? e.message : tt('Não foi possível aplicar o cupom')
  } finally {
    couponBusy.value = false
  }
}

async function removeCoupon(registration: Registration) {
  actionError.value = ''
  try {
    await api.removeCoupon(registration.id)
    registrations.value = await api.myRegistrations()
  } catch (e) {
    actionError.value = e instanceof Error ? e.message : tt('Não foi possível remover o cupom')
  }
}

async function pay(registration: Registration) {
  payingId.value = registration.id
  actionError.value = ''
  try {
    const { checkout_url, paid } = await api.startPayment(registration.id)
    if (paid || !checkout_url) {
      // cupom de 100%: o ingresso já saiu pago, sem passar pelo provedor
      notice.value = tt('Inscrição confirmada com o cupom! Seu ingresso está abaixo.')
      await load()
      payingId.value = null
      return
    }
    window.location.href = checkout_url // página de pagamento do provedor
  } catch (e) {
    actionError.value = e instanceof Error ? e.message : tt('Não foi possível iniciar o pagamento')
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
      notice.value = updated.status === 'pago' ? tt('Pagamento confirmado! Seu ingresso está abaixo.') : tt('Pagamento ainda em análise. Atualizamos assim que o banco confirmar.')
      await load()
    } catch {
      notice.value = tt('Não conseguimos confirmar agora. Se você pagou, o ingresso aparece aqui em instantes.')
    }
  }
  await router.replace({ name: 'my-registrations' })
}

const zoomCode = ref<string | null>(null)

const badge: Record<RegistrationStatus, string> = {
  pendente: 'bg-amber-100 text-amber-800 dark:bg-amber-900/50 dark:text-amber-200',
  pago: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/50 dark:text-emerald-200',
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
      notice.value = tt('Entrada confirmada na portaria. Bom evento!')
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
    actionError.value = e instanceof Error ? e.message : tt('Não foi possível sair da lista de espera')
  }
}

const claimingId = ref<number | null>(null)

async function claimOffer(entry: WaitlistEntry) {
  claimingId.value = entry.ticket_id
  actionError.value = ''
  try {
    await api.claimWaitlist(entry.ticket_id)
    notice.value = tt('Vaga confirmada! Seu ingresso está abaixo.')
    await load()
  } catch (e) {
    actionError.value = e instanceof Error ? e.message : tt('Não foi possível confirmar a vaga (talvez o prazo tenha passado)')
    waitlist.value = await api.myWaitlist().catch(() => [])
  } finally {
    claimingId.value = null
  }
}

async function load() {
  if (route.query.reservado) notice.value = tt('Vaga reservada! Se tiver um cupom, aplique abaixo e depois clique em Pagar agora.')
  try {
    registrations.value = await api.myRegistrations()
    waitlist.value = await api.myWaitlist().catch(() => [])
    await confirmReturn()
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Erro ao carregar seus ingressos')
  } finally {
    loading.value = false
  }
}

async function cancel(registration: Registration) {
  const ok = await confirmDialog({
    title: tt('Cancelar inscrição'),
    message: registration.status === 'pago' && registration.price_paid && Number(registration.price_paid) > 0
      ? tt('Cancelar a inscrição em "{title}"? O valor pago será estornado.', { title: registration.event_title })
      : tt('Cancelar a inscrição em "{title}"? A vaga volta a ficar disponível.', { title: registration.event_title }),
    confirmText: tt('Cancelar inscrição'),
    cancelText: 'Manter',
    danger: true,
  })
  if (!ok) return
  actionError.value = ''
  try {
    await api.cancelRegistration(registration.id)
    registrations.value = registrations.value.filter((r) => r.id !== registration.id)
  } catch (e) {
    actionError.value = e instanceof Error ? e.message : tt('Não foi possível cancelar')
  }
}

onMounted(load)
</script>

<template>
  <section>
    <h1 class="text-2xl font-extrabold">{{ tt('Meus ingressos') }}</h1>
    <ErrorMessage v-if="error" :message="error" class="mt-4" />
    <ErrorMessage v-if="actionError" :message="actionError" class="mt-4" />
    <p v-if="notice" role="status" class="mt-4 rounded-xl bg-brand-soft px-4 py-3 text-sm font-medium text-heading">{{ notice }}</p>
    <section v-if="waitlist.length" class="mt-6">
      <h2 class="text-lg font-bold text-heading">{{ tt('Lista de espera') }}</h2>
      <p class="text-sm text-ink-soft">{{ tt('Quando abrir uma vaga, o primeiro da fila recebe o ingresso automaticamente e é avisado.') }}</p>
      <ul class="mt-3 space-y-2">
        <li v-for="w in waitlist" :key="w.ticket_id" class="card flex flex-wrap items-center justify-between gap-3 p-4">
          <div>
            <RouterLink :to="{ name: 'event', params: { id: w.event_id } }" class="font-semibold hover:underline">{{ w.event_title }}</RouterLink>
            <p class="text-sm first-letter:uppercase text-ink-mute">{{ formatDateTime(w.event_starts_at) }} · {{ w.ticket_name }}</p>
            <p v-if="w.offered" class="mt-1 text-sm font-semibold text-amber-700 dark:text-amber-300">
              {{ tt('Vaga aberta! Confirme até {date} ou ela passa para o próximo.', { date: formatDateTime(w.claim_deadline!) }) }}
            </p>
          </div>
          <div class="flex items-center gap-3">
            <span v-if="!w.offered" class="rounded-full bg-sunken px-3 py-1 text-xs font-semibold text-ink-soft">{{ tt('{n}º na fila', { n: w.position }) }}</span>
            <button
              v-if="w.offered"
              type="button"
              class="btn-primary"
              :disabled="claimingId === w.ticket_id"
              @click="claimOffer(w)"
            >
              {{ tt('Confirmar vaga') }}
            </button>
            <button type="button" class="btn-secondary" @click="leaveQueue(w)">{{ tt('Sair da fila') }}</button>
          </div>
        </li>
      </ul>
    </section>

    <div v-if="loading" class="mt-4 space-y-3" aria-busy="true">
      <div v-for="n in 3" :key="n" class="h-20 animate-pulse rounded-2xl bg-sunken" />
    </div>

    <p v-else-if="!error && registrations.length === 0" class="mt-6 rounded-2xl border-2 border-dashed border-line-strong p-10 text-center text-ink-mute">
      <span class="block text-lg font-bold text-ink-soft">{{ tt('Nenhum ingresso por aqui ainda') }}</span>
      <span class="mt-1 block">{{ tt('Escolha um evento e garanta sua vaga.') }}</span>
      <RouterLink :to="{ name: 'home' }" class="btn-primary mt-4">{{ tt('Ver eventos') }}</RouterLink>
    </p>

    <ul v-else class="mt-6 space-y-3">
      <li v-for="r in registrationsPage" :key="r.id" class="card flex flex-wrap items-center justify-between gap-3 p-4">
        <div>
          <RouterLink :to="{ name: 'event', params: { id: r.event_id } }" class="font-semibold hover:underline">
            {{ r.event_title }}
          </RouterLink>
          <p class="text-sm first-letter:uppercase text-ink-mute">{{ formatDateTime(r.event_starts_at) }} · {{ r.ticket_name }}</p>
          <p v-if="r.pay_until" class="text-xs text-amber-700 dark:text-amber-300">{{ tt('Reservado até {date}: pague para garantir a vaga.', { date: formatDateTime(r.pay_until) }) }}</p>
          <div v-if="r.needs_payment" class="mt-1 text-sm">
            <p v-if="r.coupon_code" class="text-ink-soft">
              {{ tt('Cupom') }} <strong>{{ r.coupon_code }}</strong> {{ tt('aplicado: pague {amount}', { amount: formatMoney(r.amount_due ?? 0) }) }}
              <button type="button" class="ml-2 underline" @click="removeCoupon(r)">{{ tt('remover') }}</button>
            </p>
            <template v-else>
              <button v-if="couponOpen !== r.id" type="button" class="underline text-ink-soft" @click="couponOpen = r.id">{{ tt('Tenho um cupom') }}</button>
              <form v-else class="flex gap-2" @submit.prevent="applyCoupon(r)">
                <input v-model="couponCode" class="input !py-1 uppercase" maxlength="20" :placeholder="tt('CÓDIGO')" :aria-label="tt('Código do cupom')" required />
                <button class="btn-secondary" :disabled="couponBusy">{{ tt('Aplicar') }}</button>
              </form>
            </template>
          </div>
        </div>
        <div class="flex items-center gap-3">
          <span v-if="r.price_paid !== null" class="text-sm font-semibold">{{ formatMoney(r.price_paid) }}</span>
          <span class="rounded-full px-2.5 py-0.5 text-xs font-semibold capitalize" :class="badge[r.status]">
            {{ r.status }}
          </span>
          <button v-if="r.needs_payment" class="btn-primary" :disabled="payingId === r.id" @click="pay(r)">
            {{ payingId === r.id ? tt('Abrindo…') : tt('Pagar agora') }}
          </button>
          <button v-if="r.code && r.status === 'pago'" class="btn-primary" @click="openId = openId === r.id ? null : r.id">
            {{ openId === r.id ? 'Ocultar' : tt('Ver ingresso') }}
          </button>
          <button
            v-if="r.status === 'pago' && r.price_paid && Number(r.price_paid) > 0"
            type="button"
            class="btn-secondary"
            @click="transferOpen = transferOpen === r.id ? null : r.id"
          >
            {{ tt('Transferir') }}
          </button>
          <button v-if="r.status !== 'usado'" class="btn-secondary !text-danger" @click="cancel(r)">{{ tt('Cancelar') }}</button>
        </div>
        <form
          v-if="transferOpen === r.id"
          class="mt-2 flex w-full flex-wrap items-end gap-2 border-t border-line pt-3"
          @submit.prevent="transfer(r)"
        >
          <div class="grow">
            <label class="label" :for="`transfer-email-${r.id}`">{{ tt('E-mail de quem vai receber o ingresso (precisa já ter conta no Sport Agora)') }}</label>
            <input :id="`transfer-email-${r.id}`" v-model="transferEmail" class="input mt-1 w-full" type="email" required />
          </div>
          <button class="btn-primary" :disabled="transferBusy">{{ transferBusy ? '…' : tt('Transferir') }}</button>
        </form>
        <div v-if="r.status === 'usado' && openId === r.id" class="w-full border-t border-line pt-4 text-center">
          <p class="font-semibold text-heading">{{ tt('Ingresso utilizado: entrada confirmada na portaria.') }}</p>
        </div>
        <div v-else-if="r.code && openId === r.id" class="flex w-full flex-col items-center gap-2 border-t border-line pt-4">
          <button type="button" class="rounded-xl focus-visible:outline focus-visible:outline-2" :aria-label="tt('Ampliar QR code')" @click="zoomCode = r.code">
            <QrCode :value="r.code" />
          </button>
          <p class="text-sm text-ink-soft">{{ tt('Mostre este QR code na portaria.') }} <button type="button" class="font-semibold text-heading underline" @click="zoomCode = r.code">{{ tt('Ampliar') }}</button></p>
          <p class="break-all text-center font-mono text-xs text-ink-mute">{{ r.code }}</p>
        </div>
      </li>
    </ul>
    <Pager :total="pageTotal" :limit="10" :offset="pageOffset" @go="goPage" />

    <!-- QR em tela cheia: fundo branco para a câmera da portaria ler de longe -->
    <div
      v-if="zoomCode"
      class="fixed inset-0 z-50 flex flex-col items-center justify-center gap-4 bg-white p-6"
      role="dialog"
      aria-modal="true"
      :aria-label="tt('QR code do ingresso')"
      @click="zoomCode = null"
      @keydown.esc="zoomCode = null"
    >
      <QrCode :value="zoomCode" :size="640" class="h-auto w-[min(80vw,80vh)] max-w-md" />
      <p class="font-mono text-sm text-slate-600">{{ zoomCode }}</p>
      <button type="button" class="btn-primary" autofocus @click.stop="zoomCode = null">{{ tt('Fechar') }}</button>
    </div>
  </section>
</template>
