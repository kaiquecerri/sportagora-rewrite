<script setup lang="ts">
import { tt } from '@/lib/i18n'
import { onMounted, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { api, type MyPlan, type Plan } from '@/api'
import ErrorMessage from '@/components/ErrorMessage.vue'
import { formatDateTime, formatMoney } from '@/lib/format'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const plans = ref<Plan[]>([])
const mine = ref<MyPlan | null>(null)
const error = ref('')
const notice = ref('')
const busy = ref<string | null>(null)

async function loadMine() {
  if (auth.isLoggedIn) mine.value = await api.myPlan().catch(() => null)
}

// ao voltar do checkout o Mercado Pago manda ?order_id=...: confirmamos direto com ele
async function confirmReturn() {
  if ((!route.query.order_id && !route.query.payment_id) || !auth.isLoggedIn) return
  try {
    mine.value = await api.syncPlanPayment()
    notice.value = tt('Pagamento confirmado! Seu plano já está ativo.')
  } catch {
    notice.value = tt('Ainda não conseguimos confirmar o pagamento. Se você pagou, o plano é ativado em instantes.')
  }
  await router.replace({ name: 'plans' })
}

async function buy(plan: Plan) {
  if (!auth.isLoggedIn) {
    await router.push({ name: 'login', query: { redirect: '/planos' } })
    return
  }
  busy.value = plan.code
  error.value = ''
  try {
    const { checkout_url } = await api.planCheckout(plan.code)
    window.location.href = checkout_url
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Não foi possível iniciar o pagamento')
    busy.value = null
  }
}

const limitText = (p: Plan) => (p.max_events === null ? tt('Eventos ativos ilimitados') : tt('Até {n} eventos ativos ao mesmo tempo', { n: p.max_events }))

onMounted(async () => {
  try {
    plans.value = await api.listPlans()
    await loadMine()
    await confirmReturn()
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Erro ao carregar os planos')
  }
})
</script>

<template>
  <section>
    <h1 class="text-center text-3xl font-extrabold text-heading">{{ tt('Planos para organizadores') }}</h1>
    <p class="mx-auto mt-2 max-w-xl text-center text-ink-soft">
      {{ tt('Participar de eventos é sempre grátis. Os planos aumentam quantos eventos você mantém no ar ao mesmo tempo.') }}
    </p>

    <ErrorMessage v-if="error" :message="error" class="mx-auto mt-4 max-w-xl" />
    <p v-if="notice" role="status" class="mx-auto mt-4 max-w-xl rounded-xl bg-brand-soft px-4 py-3 text-sm font-medium text-heading">{{ notice }}</p>

    <p v-if="mine" class="mx-auto mt-6 max-w-xl rounded-xl border border-line bg-surface px-4 py-3 text-center text-sm">
      {{ tt('Seu plano:') }} <strong>{{ tt(mine.plan.name) }}</strong>
      <template v-if="mine.expires_at"> {{ tt('· vale até {date}', { date: formatDateTime(mine.expires_at) }) }}</template>
      · {{ mine.active_events }} {{ mine.active_events === 1 ? tt('evento ativo') : tt('eventos ativos') }}
      <template v-if="mine.plan.max_events !== null">{{ ' ' + tt('de {n}', { n: mine.plan.max_events }) }}</template>
    </p>

    <div class="mt-8 grid gap-6 md:grid-cols-3">
      <article
        v-for="(p, i) in plans"
        :key="p.code"
        class="card relative flex flex-col p-6"
        :class="[mine?.plan.code === p.code && 'ring-2 ring-brand-500', i === 1 && mine?.plan.code !== p.code && 'ring-2 ring-accent-400 md:-translate-y-2']"
      >
        <span v-if="i === 1" class="absolute -top-3 left-6 rounded-full bg-accent-400 px-3 py-0.5 text-xs font-extrabold text-slate-900 shadow">{{ tt('Mais popular') }}</span>
        <h2 class="text-xl font-extrabold text-heading">{{ tt(p.name) }}</h2>
        <p class="mt-2 text-3xl font-extrabold">
          {{ Number(p.price) === 0 ? tt('Grátis') : formatMoney(p.price) }}
          <span v-if="Number(p.price) > 0" class="text-sm font-medium text-ink-mute">{{ tt('/ {n} dias', { n: p.days }) }}</span>
        </p>
        <ul class="mt-4 flex-1 space-y-2 text-sm text-ink-soft">
          <li>✓ {{ limitText(p) }}</li>
          <li>{{ tt('✓ Ingressos grátis e pagos') }}</li>
          <li>{{ tt('✓ QR code e portaria') }}</li>
        </ul>
        <p v-if="mine?.plan.code === p.code" class="mt-4 text-center text-sm font-semibold text-heading">{{ tt('Plano atual') }}</p>
        <button v-else-if="Number(p.price) > 0" class="btn-primary mt-4" :disabled="busy === p.code" @click="buy(p)">
          {{ busy === p.code ? tt('Abrindo…') : 'Assinar' }}
        </button>
        <RouterLink v-else-if="!auth.isLoggedIn" :to="{ name: 'register' }" class="btn-secondary mt-4">{{ tt('Criar conta grátis') }}</RouterLink>
        <p v-else class="mt-4 text-center text-sm text-ink-mute">{{ tt('Incluído em toda conta') }}</p>
      </article>
    </div>
    <p class="mt-6 text-center text-xs text-ink-mute">
      {{ tt('A compra vale por 30 dias e não renova sozinha. Passado o prazo você volta ao plano gratuito, sem perder nenhum evento.') }}
    </p>
  </section>
</template>
