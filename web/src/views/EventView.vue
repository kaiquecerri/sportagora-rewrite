<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { api, type EventItem, type Ticket } from '@/api'
import ErrorMessage from '@/components/ErrorMessage.vue'
import ImageUpload from '@/components/ImageUpload.vue'
import { formatDateTime, formatMoney, hasStarted } from '@/lib/format'
import { useAuthStore } from '@/stores/auth'

const props = defineProps<{ id: number }>()

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

const event = ref<EventItem | null>(null)
const tickets = ref<Ticket[]>([])
const loading = ref(true)
const error = ref('')
const actionError = ref('')
const success = ref('')
const busyTicket = ref<number | null>(null)

const newTicket = reactive({ name: '', value: 0, quantity: 50 })
const savingTicket = ref(false)

const isOwner = computed(
  () => !!auth.user && !!event.value && (auth.user.id === event.value.user_id || auth.isAdmin),
)
const ended = computed(() => !!event.value && hasStarted(event.value.ends_at))

async function load() {
  loading.value = true
  error.value = ''
  try {
    const [ev, tk] = await Promise.all([api.getEvent(props.id), api.listTickets(props.id)])
    event.value = ev
    tickets.value = tk
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Erro ao carregar o evento'
  } finally {
    loading.value = false
  }
}

async function register(ticket: Ticket) {
  if (!auth.isLoggedIn) {
    await router.push({ name: 'login', query: { redirect: route.fullPath } })
    return
  }
  busyTicket.value = ticket.id
  actionError.value = ''
  success.value = ''
  try {
    await api.register(ticket.id)
    success.value =
      Number(ticket.value) === 0
        ? 'Inscrição confirmada! Veja em "Meus ingressos".'
        : 'Vaga reservada! O pagamento será liberado em breve; veja em "Meus ingressos".'
    tickets.value = await api.listTickets(props.id)
  } catch (e) {
    actionError.value = e instanceof Error ? e.message : 'Não foi possível se inscrever'
    tickets.value = await api.listTickets(props.id).catch(() => tickets.value)
  } finally {
    busyTicket.value = null
  }
}

async function addTicket() {
  savingTicket.value = true
  actionError.value = ''
  try {
    await api.createTicket(props.id, {
      name: newTicket.name,
      value: Number(newTicket.value),
      quantity: Number(newTicket.quantity),
    })
    newTicket.name = ''
    newTicket.value = 0
    tickets.value = await api.listTickets(props.id)
  } catch (e) {
    actionError.value = e instanceof Error ? e.message : 'Não foi possível criar o ingresso'
  } finally {
    savingTicket.value = false
  }
}

async function uploadBanner(file: File) {
  event.value = await api.uploadEventBanner(props.id, file)
}

async function removeBanner() {
  event.value = await api.removeEventBanner(props.id)
}

async function removeEvent() {
  if (!window.confirm('Desativar este evento? Ele deixará de aparecer para todos.')) return
  try {
    await api.deleteEvent(props.id)
    await router.push({ name: 'home' })
  } catch (e) {
    actionError.value = e instanceof Error ? e.message : 'Não foi possível desativar o evento'
  }
}

onMounted(load)
</script>

<template>
  <p v-if="loading" class="text-slate-500">Carregando…</p>

  <section v-else-if="error">
    <ErrorMessage :message="error" />
    <RouterLink :to="{ name: 'home' }" class="btn-secondary mt-4">Voltar</RouterLink>
  </section>

  <article v-else-if="event">
    <RouterLink :to="{ name: 'home' }" class="text-sm text-brand-700 hover:underline">← Todos os eventos</RouterLink>

    <img
      v-if="event.banner"
      :src="event.banner"
      :alt="event.title"
      class="mt-3 aspect-video max-h-96 w-full rounded-3xl object-cover shadow-lg"
    />

    <header class="mt-3">
      <span class="rounded-full bg-accent-400 px-3 py-1 text-xs font-bold text-slate-900">
        {{ event.sport.name }}
      </span>
      <h1 class="mt-2 text-3xl font-extrabold tracking-tight text-brand-700">{{ event.title }}</h1>
      <p class="mt-2 first-letter:uppercase text-slate-600">
        {{ formatDateTime(event.starts_at) }} até {{ formatDateTime(event.ends_at) }}
      </p>
      <p class="text-slate-600">
        <template v-if="event.address.street">{{ event.address.street }}, {{ event.address.house_number }} · </template>
        {{ event.address.city }} · {{ event.address.uf }}
      </p>
    </header>

    <p class="mt-6 whitespace-pre-line text-slate-700">{{ event.description }}</p>

    <h2 class="mt-10 text-xl font-bold">Ingressos</h2>
    <ErrorMessage v-if="actionError" :message="actionError" class="mt-3" />
    <p v-if="success" role="status" class="mt-3 rounded-lg border border-brand-100 bg-brand-50 px-3 py-2 text-sm text-brand-700">
      {{ success }}
    </p>

    <p v-if="tickets.length === 0" class="mt-3 text-slate-500">Ainda não há ingressos disponíveis.</p>
    <ul v-else class="mt-3 space-y-3">
      <li v-for="ticket in tickets" :key="ticket.id" class="card flex items-center justify-between gap-4 p-4">
        <div>
          <p class="font-semibold">{{ ticket.name }}</p>
          <p class="text-sm text-slate-500">
            {{ ticket.available > 0 ? `${ticket.available} de ${ticket.quantity} disponíveis` : 'Esgotado' }}
          </p>
        </div>
        <div class="flex items-center gap-4">
          <span class="text-lg font-bold">{{ formatMoney(ticket.value) }}</span>
          <button
            class="btn-primary"
            :disabled="ticket.available === 0 || ended || busyTicket === ticket.id"
            @click="register(ticket)"
          >
            {{ ended ? 'Encerrado' : ticket.available === 0 ? 'Esgotado' : busyTicket === ticket.id ? '…' : 'Inscrever-se' }}
          </button>
        </div>
      </li>
    </ul>

    <section v-if="isOwner" class="card mt-10 space-y-4 p-5">
      <h2 class="text-lg font-bold">Gerenciar evento</h2>
      <ImageUpload
        label="Imagem de capa"
        :src="event.banner"
        :removable="!!event.banner"
        preview-class="aspect-video w-48"
        :upload="uploadBanner"
        :remove="removeBanner"
      />
      <form class="grid gap-3 sm:grid-cols-4" @submit.prevent="addTicket">
        <div class="sm:col-span-2">
          <label class="label" for="t-name">Novo ingresso</label>
          <input id="t-name" v-model="newTicket.name" class="input" maxlength="30" placeholder="Inteira" required />
        </div>
        <div>
          <label class="label" for="t-value">Valor (R$)</label>
          <input id="t-value" v-model.number="newTicket.value" class="input" type="number" min="0" step="0.01" required />
        </div>
        <div>
          <label class="label" for="t-qty">Quantidade</label>
          <input id="t-qty" v-model.number="newTicket.quantity" class="input" type="number" min="1" max="100000" required />
        </div>
        <button class="btn-primary sm:col-span-4 sm:w-fit" :disabled="savingTicket">Adicionar ingresso</button>
      </form>
      <button class="btn-danger" @click="removeEvent">Desativar evento</button>
    </section>
  </article>
</template>
