<script setup lang="ts">
import { tt } from '@/lib/i18n'
import { computed, onMounted, reactive, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import {
  api,
  type EventItem,
  type Coupon,
  type EventPhoto,
  type EventQuestion,
  type GroupRegistrationItem,
  type MyReview,
  type Organizer,
  type ReportReason,
  type ResultRow,
  type ReviewSummary,
  type Sponsor,
  type Ticket,
  type WaitlistEntry,
} from '@/api'
import { confirmDialog } from '@/lib/confirm'
import ErrorMessage from '@/components/ErrorMessage.vue'
import EventBanner from '@/components/EventBanner.vue'
import { formatDateTime, formatMoney, hasStarted } from '@/lib/format'
import { validateImageFile } from '@/lib/media'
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

// ---------- compra em grupo ----------
const groupOpenTicket = ref<number | null>(null)
const groupEmails = ref('')
const groupBusy = ref(false)
const groupResults = ref<GroupRegistrationItem[]>([])
const groupError = ref('')

function toggleGroupForm(ticket: Ticket) {
  groupOpenTicket.value = groupOpenTicket.value === ticket.id ? null : ticket.id
  groupEmails.value = ''
  groupResults.value = []
  groupError.value = ''
}

async function submitGroup(ticket: Ticket) {
  const emails = groupEmails.value
    .split(/[\n,;]+/)
    .map((e) => e.trim())
    .filter(Boolean)
  if (!emails.length) return
  groupBusy.value = true
  groupError.value = ''
  try {
    groupResults.value = await api.registerGroup(ticket.id, emails)
    tickets.value = await api.listTickets(props.id)
    await loadMine()
  } catch (e) {
    groupError.value = e instanceof Error ? e.message : tt('Não foi possível concluir a compra em grupo')
  } finally {
    groupBusy.value = false
  }
}

// ---------- denúncia ----------
const reporting = ref(false)
const report = reactive({ reason: 'enganoso' as ReportReason, details: '' })
const reportBusy = ref(false)
const reportMsg = ref('')
const reportError = ref('')

async function sendReport() {
  reportBusy.value = true
  reportError.value = ''
  try {
    await api.reportEvent(props.id, report.reason, report.details.trim() || undefined)
    reportMsg.value = tt('Denúncia enviada. Obrigado: nossa equipe vai analisar.')
    reporting.value = false
  } catch (e) {
    reportError.value = e instanceof Error ? e.message : tt('Não foi possível enviar a denúncia')
  } finally {
    reportBusy.value = false
  }
}
function startReport() {
  if (!auth.isLoggedIn) {
    void router.push({ name: 'login', query: { redirect: route.fullPath } })
    return
  }
  reporting.value = !reporting.value
}

const editing = ref<number | null>(null)
const edit = reactive({ name: '', value: 0, quantity: 1 })
const savingEdit = ref(false)

function startEdit(ticket: Ticket) {
  editing.value = ticket.id
  edit.name = ticket.name
  edit.value = Number(ticket.value)
  edit.quantity = ticket.quantity
  actionError.value = ''
}

async function saveEdit(ticket: Ticket) {
  savingEdit.value = true
  actionError.value = ''
  try {
    await api.updateTicket(ticket.id, { name: edit.name, value: Number(edit.value), quantity: Number(edit.quantity) })
    editing.value = null
    tickets.value = await api.listTickets(props.id)
  } catch (e) {
    actionError.value = e instanceof Error ? e.message : tt('Não foi possível salvar o ingresso')
  } finally {
    savingEdit.value = false
  }
}

// ---------- preço por lote ----------
function batchLabel(ticket: Ticket): string {
  let remaining = ticket.sold
  for (const [i, b] of ticket.batches.entries()) {
    if (remaining < b.quantity) return `${i + 1}º lote`
    remaining -= b.quantity
  }
  return `${ticket.batches.length}º lote`
}

const batchesOpen = ref<number | null>(null)
const batchRows = ref<{ quantity: number; value: number }[]>([])
const batchesBusy = ref(false)
const batchesError = ref('')

function toggleBatches(ticket: Ticket) {
  if (batchesOpen.value === ticket.id) {
    batchesOpen.value = null
    return
  }
  batchesOpen.value = ticket.id
  batchesError.value = ''
  batchRows.value = ticket.batches.length
    ? ticket.batches.map((b) => ({ quantity: b.quantity, value: Number(b.value) }))
    : [{ quantity: ticket.quantity, value: Number(ticket.value) }]
}

function addBatchRow() {
  batchRows.value.push({ quantity: 1, value: 0 })
}

function removeBatchRow(i: number) {
  batchRows.value.splice(i, 1)
}

async function saveBatches(ticket: Ticket) {
  batchesBusy.value = true
  batchesError.value = ''
  try {
    await api.setTicketBatches(
      ticket.id,
      batchRows.value.map((r) => ({ quantity: Number(r.quantity), value: Number(r.value).toFixed(2) })),
    )
    batchesOpen.value = null
    tickets.value = await api.listTickets(props.id)
  } catch (e) {
    batchesError.value = e instanceof Error ? e.message : tt('Não foi possível salvar os lotes')
  } finally {
    batchesBusy.value = false
  }
}

async function clearBatches(ticket: Ticket) {
  batchesBusy.value = true
  batchesError.value = ''
  try {
    await api.setTicketBatches(ticket.id, [])
    batchesOpen.value = null
    tickets.value = await api.listTickets(props.id)
  } catch (e) {
    batchesError.value = e instanceof Error ? e.message : tt('Não foi possível remover os lotes')
  } finally {
    batchesBusy.value = false
  }
}

// ---------- minha inscrição neste evento ----------
const myTicketIds = ref<number[]>([])
async function loadMine() {
  const rows = auth.isLoggedIn ? await api.myRegistrations().catch(() => []) : []
  myTicketIds.value = rows.filter((r) => r.event_id === props.id).map((r) => r.ticket_id)
}
const registeredHere = computed(() => myTicketIds.value.length > 0)

// ---------- lista de espera ----------
const waitlist = ref<WaitlistEntry[]>([])
const waitBusy = ref<number | null>(null)
const waitError = ref('')

function waitingFor(ticket: Ticket): WaitlistEntry | undefined {
  return waitlist.value.find((w) => w.ticket_id === ticket.id)
}

async function loadWaitlist() {
  waitlist.value = auth.isLoggedIn ? await api.myWaitlist().catch(() => []) : []
}

async function joinQueue(ticket: Ticket) {
  if (!auth.isLoggedIn) {
    await router.push({ name: 'login', query: { redirect: route.fullPath } })
    return
  }
  waitBusy.value = ticket.id
  waitError.value = ''
  try {
    await api.joinWaitlist(ticket.id)
    await loadMine()
    await loadWaitlist()
    await loadFavorite()
    await loadReviews()
    await loadCoupons()
  } catch (e) {
    waitError.value = e instanceof Error ? e.message : tt('Não foi possível entrar na lista de espera')
    tickets.value = await api.listTickets(props.id).catch(() => tickets.value) // pode ter aberto vaga
  } finally {
    waitBusy.value = null
  }
}

async function leaveQueue(ticket: Ticket) {
  waitBusy.value = ticket.id
  waitError.value = ''
  try {
    await api.leaveWaitlist(ticket.id)
    await loadWaitlist()
  } catch (e) {
    waitError.value = e instanceof Error ? e.message : tt('Não foi possível sair da lista de espera')
  } finally {
    waitBusy.value = null
  }
}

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
    await Promise.all([loadWaitlist(), loadOrganizer(), loadQuestions(), loadExtras()])
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Erro ao carregar o evento')
  } finally {
    loading.value = false
  }
}

// ---------- seguir organizador ----------
const organizer = ref<Organizer | null>(null)
const followBusy = ref(false)

async function loadOrganizer() {
  if (!event.value) return
  organizer.value = await api.getOrganizer(event.value.user_id).catch(() => null)
  if (organizer.value && auth.isLoggedIn && auth.user?.id !== event.value.user_id) {
    const status = await api.followStatus(event.value.user_id).catch(() => null)
    if (status) organizer.value.following = status.following
  }
}

async function toggleFollow() {
  if (!auth.isLoggedIn) {
    await router.push({ name: 'login', query: { redirect: route.fullPath } })
    return
  }
  if (!organizer.value) return
  followBusy.value = true
  try {
    if (organizer.value.following) {
      await api.unfollowOrganizer(organizer.value.id)
      organizer.value.following = false
    } else {
      await api.followOrganizer(organizer.value.id)
      organizer.value.following = true
    }
  } catch (e) {
    actionError.value = e instanceof Error ? e.message : tt('Não foi possível atualizar')
  } finally {
    followBusy.value = false
  }
}

// ---------- patrocinadores, resultados e galeria ----------
const sponsors = ref<Sponsor[]>([])
const results = ref<ResultRow[]>([])
const photos = ref<EventPhoto[]>([])
const pendingPhotos = ref<EventPhoto[]>([])
const photoNotice = ref('')
const extrasError = ref('')
const sponsorForm = reactive({ name: '', url: '' })
const sponsorFile = ref<File | null>(null)
const resultsText = ref('')
const extrasBusy = ref(false)

async function loadExtras() {
  if (!event.value) return
  const id = event.value.id
  ;[sponsors.value, results.value, photos.value] = await Promise.all([
    api.listSponsors(id).catch(() => []),
    api.listResults(id).catch(() => []),
    api.listPhotos(id).catch(() => []),
  ])
  pendingPhotos.value = isOwner.value ? await api.pendingPhotos(id).catch(() => []) : []
  resultsText.value = results.value.map((r) => (r.detail ? `${r.name} | ${r.detail}` : r.name)).join('\n')
}

function pickFile(e: Event): File | null {
  const file = (e.target as HTMLInputElement).files?.[0] ?? null
  const problem = file ? validateImageFile(file) : null
  extrasError.value = problem ?? ''
  return problem ? null : file
}

async function runExtra(action: () => Promise<unknown>, fallback: string) {
  extrasBusy.value = true
  extrasError.value = ''
  try {
    await action()
    await loadExtras()
  } catch (e) {
    extrasError.value = e instanceof Error ? e.message : fallback
  } finally {
    extrasBusy.value = false
  }
}

async function addSponsor() {
  if (!event.value || !sponsorFile.value || !sponsorForm.name.trim()) {
    extrasError.value = tt('Informe o nome e escolha o logo.')
    return
  }
  const file = sponsorFile.value
  await runExtra(() => api.addSponsor(event.value!.id, file, sponsorForm.name.trim(), sponsorForm.url.trim()), tt('Não foi possível adicionar'))
  if (!extrasError.value) {
    sponsorForm.name = ''
    sponsorForm.url = ''
    sponsorFile.value = null
  }
}

async function saveResults() {
  if (!event.value) return
  const items = resultsText.value
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line) => {
      const [name, ...rest] = line.split('|')
      return { name: name!.trim(), detail: rest.join('|').trim() || undefined }
    })
  await runExtra(() => api.setResults(event.value!.id, items), tt('Não foi possível salvar o resultado'))
}

async function uploadPhoto(e: Event) {
  const file = pickFile(e)
  ;(e.target as HTMLInputElement).value = ''
  if (!file || !event.value) return
  if (!auth.isLoggedIn) {
    await router.push({ name: 'login', query: { redirect: route.fullPath } })
    return
  }
  photoNotice.value = ''
  await runExtra(async () => {
    const created = await api.addPhoto(event.value!.id, file)
    if (created.status === 'pendente') photoNotice.value = tt('Foto enviada! Ela aparece na galeria depois que o organizador aprovar.')
  }, tt('Não foi possível enviar a foto'))
}

async function moderate(p: EventPhoto, action: 'approve' | 'reject') {
  await runExtra(() => api.moderatePhoto(p.id, action), tt('Não foi possível concluir'))
}

async function reportPhoto(p: EventPhoto) {
  if (!auth.isLoggedIn) {
    await router.push({ name: 'login', query: { redirect: route.fullPath } })
    return
  }
  const ok = await confirmDialog({ title: tt('Denunciar foto'), message: tt('Denunciar esta foto como imprópria? Várias denúncias a tiram do ar.'), confirmText: tt('Denunciar'), danger: true })
  if (!ok) return
  await runExtra(async () => {
    await api.reportPhoto(p.id)
    photoNotice.value = tt('Denúncia enviada. Obrigado!')
  }, tt('Não foi possível denunciar'))
}

async function removePhoto(p: EventPhoto) {
  const ok = await confirmDialog({ title: tt('Remover foto'), message: tt('Remover esta foto da galeria?'), confirmText: tt('Remover'), danger: true })
  if (ok) await runExtra(() => api.removePhoto(p.id), tt('Não foi possível remover'))
}

async function removeSponsor(s: Sponsor) {
  const ok = await confirmDialog({ title: tt('Remover patrocinador'), message: tt('Remover {name}?', { name: s.name }), confirmText: tt('Remover'), danger: true })
  if (ok) await runExtra(() => api.removeSponsor(s.id), tt('Não foi possível remover'))
}

// ---------- perguntas e respostas ----------
const questions = ref<EventQuestion[]>([])
const newQuestion = ref('')
const askBusy = ref(false)
const askError = ref('')
const answerDrafts = reactive<Record<number, string>>({})
const answerBusy = ref<number | null>(null)

async function loadQuestions() {
  if (!event.value) return
  questions.value = await api.listQuestions(event.value.id).catch(() => [])
}

async function askQuestion() {
  if (!auth.isLoggedIn) {
    await router.push({ name: 'login', query: { redirect: route.fullPath } })
    return
  }
  if (!event.value || !newQuestion.value.trim()) return
  askBusy.value = true
  askError.value = ''
  try {
    const created = await api.askQuestion(event.value.id, newQuestion.value.trim())
    questions.value.unshift(created)
    newQuestion.value = ''
  } catch (e) {
    askError.value = e instanceof Error ? e.message : tt('Não foi possível enviar a pergunta')
  } finally {
    askBusy.value = false
  }
}

async function sendAnswer(q: EventQuestion) {
  const text = (answerDrafts[q.id] ?? '').trim()
  if (!text) return
  answerBusy.value = q.id
  try {
    const updated = await api.answerQuestion(q.id, text)
    const i = questions.value.findIndex((x) => x.id === q.id)
    if (i !== -1) questions.value[i] = updated
    delete answerDrafts[q.id]
  } catch (e) {
    askError.value = e instanceof Error ? e.message : tt('Não foi possível responder')
  } finally {
    answerBusy.value = null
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
    const registration = await api.register(ticket.id)
    if (registration.needs_payment) {
      // ingresso pago: a vaga fica reservada por um tempo; em Meus ingressos dá para usar um cupom e pagar
      await router.push({ name: 'my-registrations', query: { reservado: '1' } })
      return
    }
    success.value =
      Number(ticket.value) === 0
        ? tt('Inscrição confirmada! Veja em "Meus ingressos".')
        : tt('Vaga reservada! Pague em "Meus ingressos".')
    tickets.value = await api.listTickets(props.id)
    await loadMine()
  } catch (e) {
    actionError.value = e instanceof Error ? e.message : tt('Não foi possível se inscrever')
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
    actionError.value = e instanceof Error ? e.message : tt('Não foi possível criar o ingresso')
  } finally {
    savingTicket.value = false
  }
}

async function removeEvent() {
  const ok = await confirmDialog({
    title: tt('Desativar evento'),
    message: tt('O evento deixará de aparecer para todos. Deseja continuar?'),
    confirmText: tt('Desativar'),
    danger: true,
  })
  if (!ok) return
  try {
    await api.deleteEvent(props.id)
    await router.push({ name: 'home' })
  } catch (e) {
    actionError.value = e instanceof Error ? e.message : tt('Não foi possível desativar o evento')
  }
}

// ---------- cupons (organizador) ----------
const coupons = ref<Coupon[]>([])
const couponForm = reactive({
  code: '',
  kind: 'percent' as 'percent' | 'amount',
  percent: 10,
  amount_off: null as number | null,
  max_uses: null as number | null,
  max_uses_per_user: null as number | null,
  expires: '',
})
const couponError = ref('')

async function loadCoupons() {
  coupons.value = isOwner.value ? await api.eventCoupons(props.id).catch(() => []) : []
}

async function addCoupon() {
  couponError.value = ''
  try {
    await api.createCoupon(props.id, {
      code: couponForm.code,
      percent: couponForm.kind === 'percent' ? Number(couponForm.percent) : null,
      amount_off: couponForm.kind === 'amount' ? String(couponForm.amount_off) : null,
      max_uses: couponForm.max_uses || null,
      max_uses_per_user: couponForm.max_uses_per_user || null,
      expires_at: couponForm.expires ? new Date(couponForm.expires).toISOString() : null,
    })
    couponForm.code = ''
    await loadCoupons()
  } catch (e) {
    couponError.value = e instanceof Error ? e.message : tt('Não foi possível criar o cupom')
  }
}

async function disableCoupon(c: Coupon) {
  await api.deactivateCoupon(c.id).catch(() => undefined)
  await loadCoupons()
}

// ---------- avaliações ----------
const reviews = ref<ReviewSummary | null>(null)
const myReview = ref<MyReview | null>(null)
const reviewForm = reactive({ rating: 0, comment: '' })
const reviewBusy = ref(false)
const reviewError = ref('')

async function loadReviews() {
  reviews.value = await api.eventReviews(props.id).catch(() => null)
  myReview.value = auth.isLoggedIn ? await api.myReview(props.id).catch(() => null) : null
  reviewForm.rating = myReview.value?.rating ?? 0
  reviewForm.comment = myReview.value?.comment ?? ''
}

async function submitReview() {
  if (!reviewForm.rating) {
    reviewError.value = tt('Escolha de 1 a 5 estrelas')
    return
  }
  reviewBusy.value = true
  reviewError.value = ''
  try {
    await api.saveReview(props.id, { rating: reviewForm.rating, comment: reviewForm.comment || null })
    await loadReviews()
  } catch (e) {
    reviewError.value = e instanceof Error ? e.message : tt('Não foi possível salvar a avaliação')
  } finally {
    reviewBusy.value = false
  }
}

async function removeReview() {
  reviewBusy.value = true
  try {
    await api.deleteReview(props.id)
    await loadReviews()
  } catch (e) {
    reviewError.value = e instanceof Error ? e.message : tt('Não foi possível remover a avaliação')
  } finally {
    reviewBusy.value = false
  }
}

const stars = (n: number) => '★'.repeat(n) + '☆'.repeat(5 - n)

// ---------- repetir evento ----------
const manageTab = ref<'ingressos' | 'cupons'>('ingressos')
const repeat = reactive({ open: false, frequency: 'semanal' as 'semanal' | 'quinzenal' | 'mensal', count: 4 })
const repeating = ref(false)
const repeatMsg = ref('')

async function repeatEvent() {
  repeating.value = true
  repeatMsg.value = ''
  actionError.value = ''
  try {
    const copies = await api.repeatEvent(props.id, { frequency: repeat.frequency, count: Number(repeat.count) })
    repeatMsg.value = `${copies.length} evento(s) criado(s). Veja em tt('Meus eventos').`
    repeat.open = false
  } catch (e) {
    actionError.value = e instanceof Error ? e.message : tt('Não foi possível repetir o evento')
  } finally {
    repeating.value = false
  }
}

// ---------- clonar evento ----------
const cloning = ref(false)

async function cloneEvent() {
  cloning.value = true
  actionError.value = ''
  try {
    const copy = await api.cloneEvent(props.id)
    await router.push({ name: 'event', params: { id: copy.id } })
  } catch (e) {
    actionError.value = e instanceof Error ? e.message : tt('Não foi possível clonar o evento')
    cloning.value = false
  }
}

// ---------- favorito ----------
const favorite = ref(false)
async function loadFavorite() {
  favorite.value = auth.isLoggedIn ? (await api.myFavorites().catch(() => [])).some((e) => e.id === props.id) : false
}
async function toggleFavorite() {
  if (!auth.isLoggedIn) {
    await router.push({ name: 'login', query: { redirect: route.fullPath } })
    return
  }
  const next = !favorite.value
  favorite.value = next
  try {
    await (next ? api.favoriteEvent(props.id) : api.unfavoriteEvent(props.id))
  } catch {
    favorite.value = !next
  }
}

// ---------- compartilhar e agenda ----------
const copied = ref(false)
const calendarUrl = computed(() => `${import.meta.env.VITE_API_URL ?? '/api'}/events/${props.id}/calendar.ics`)

async function share() {
  const data = { title: event.value?.title ?? 'Sport Agora', url: window.location.href }
  if (navigator.share) {
    await navigator.share(data).catch(() => undefined)
    return
  }
  await navigator.clipboard?.writeText(data.url).catch(() => undefined)
  copied.value = true
  setTimeout(() => (copied.value = false), 2500)
}

const mapsUrl = computed(() => {
  const a = event.value?.address
  if (!a) return '#'
  const q = [a.street, a.house_number, a.district, a.city, a.uf].filter(Boolean).join(', ')
  return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(q)}`
})

onMounted(load)
</script>

<template>
  <div v-if="loading" class="space-y-3" aria-busy="true">
    <div class="h-72 animate-pulse rounded-2xl bg-sunken" />
    <div class="h-8 w-2/3 animate-pulse rounded bg-sunken" />
    <div class="h-4 w-1/2 animate-pulse rounded bg-sunken" />
  </div>

  <section v-else-if="error">
    <ErrorMessage :message="error" />
    <RouterLink :to="{ name: 'home' }" class="btn-secondary mt-4">{{ tt('Voltar') }}</RouterLink>
  </section>

  <article v-else-if="event" class="pb-20 lg:pb-0">
    <RouterLink :to="{ name: 'home' }" class="text-sm text-heading hover:underline">{{ tt('← Todos os eventos') }}</RouterLink>

    <div class="card mt-3 overflow-hidden">
      <EventBanner :event="event" big class="aspect-video max-h-96 w-full" />
      <div class="grid gap-8 p-6 lg:grid-cols-[minmax(0,1fr)_380px]">
       <div>
        <span class="rounded-full bg-accent-400 px-3 py-1 text-xs font-bold text-slate-900">{{ tt(event.sport.name) }}</span>
        <h1 class="mt-3 text-3xl font-extrabold tracking-tight text-heading">{{ event.title }}</h1>
        <p v-if="organizer" class="mt-1 flex items-center gap-2 text-sm text-ink-soft">
          {{ tt('Organizado por') }} <RouterLink :to="{ name: 'public-profile', params: { id: organizer.id } }" class="font-bold hover:underline">{{ organizer.name }}</RouterLink>
          <button
            v-if="auth.user?.id !== event.user_id"
            type="button"
            class="underline disabled:opacity-60"
            :disabled="followBusy"
            @click="toggleFollow"
          >
            {{ organizer.following ? tt('Deixar de seguir') : tt('Seguir organizador') }}
          </button>
        </p>
        <div class="mt-3 flex flex-wrap gap-2">
          <button type="button" class="btn-secondary" :aria-pressed="favorite" @click="toggleFavorite">
            {{ favorite ? tt('★ Favorito') : tt('☆ Favoritar') }}
          </button>
          <button type="button" class="btn-secondary" @click="share">{{ copied ? tt('Link copiado!') : tt('Compartilhar') }}</button>
          <a :href="calendarUrl" class="btn-secondary" download>{{ tt('Adicionar ao calendário') }}</a>
          <a :href="mapsUrl" class="btn-secondary" target="_blank" rel="noopener">{{ tt('📍 Como chegar') }}</a>
        </div>
        <p class="mt-2 font-medium first-letter:uppercase text-ink-soft">
          {{ tt('{start} até {end}', { start: formatDateTime(event.starts_at), end: formatDateTime(event.ends_at) }) }}
        </p>
        <p class="text-ink-mute">
          {{ event.address.street }}<template v-if="event.address.house_number">, {{ event.address.house_number }}</template>
          <template v-if="event.address.district"> · {{ event.address.district }}</template>
          · {{ event.address.city }}/{{ event.address.uf }}
        </p>
        <div class="rich-content mt-5 border-t border-line pt-5" v-html="event.description" />
       </div>
       <aside id="ingressos" class="scroll-mt-20 lg:sticky lg:top-20 lg:self-start" :aria-label="tt('Ingressos')">
        <h2 class="text-xl font-bold">{{ tt('Ingressos') }}</h2>
        <ErrorMessage v-if="actionError" :message="actionError" class="mt-3" />
        <p v-if="success" role="status" class="mt-3 rounded-lg border border-brand-soft bg-brand-soft px-3 py-2 text-sm text-heading">
          {{ success }}
        </p>

        <ErrorMessage v-if="waitError" :message="waitError" class="mt-3" />
        <div v-if="tickets.length === 0 && isOwner" class="mt-3 rounded-2xl border-2 border-dashed border-accent-400 p-4 text-sm">
          <p class="font-bold text-heading">{{ tt('Próximo passo: adicione um ingresso') }}</p>
          <p class="mt-1 text-ink-soft">{{ tt('Sem ingresso ninguém consegue se inscrever. Use "Gerenciar evento" aqui embaixo (pode ser grátis).') }}</p>
          <a href="#gerenciar" class="btn-primary mt-3">{{ tt('Adicionar ingresso') }}</a>
        </div>
        <p v-else-if="tickets.length === 0" class="mt-3 text-ink-mute">{{ tt('Ainda não há ingressos disponíveis.') }}</p>
        <ul v-else class="mt-3 space-y-3">
          <li v-for="ticket in tickets" :key="ticket.id" class="card p-4">
           <form v-if="editing === ticket.id" class="grid gap-3 sm:grid-cols-4" @submit.prevent="saveEdit(ticket)">
            <div class="sm:col-span-2">
              <label class="label" :for="`e-name-${ticket.id}`">{{ tt('Nome') }}</label>
              <input :id="`e-name-${ticket.id}`" v-model="edit.name" class="input" maxlength="30" required />
            </div>
            <div>
              <label class="label" :for="`e-value-${ticket.id}`">{{ tt('Valor (R$)') }}</label>
              <input :id="`e-value-${ticket.id}`" v-model.number="edit.value" class="input" type="number" min="0" step="0.01" required />
            </div>
            <div>
              <label class="label" :for="`e-qty-${ticket.id}`">{{ tt('Quantidade') }}</label>
              <input :id="`e-qty-${ticket.id}`" v-model.number="edit.quantity" class="input" type="number" :min="Math.max(1, ticket.sold)" max="100000" required />
            </div>
            <p class="text-xs text-ink-mute sm:col-span-4">{{ tt('{n} já vendido(s): a quantidade não pode ser menor que isso.', { n: ticket.sold }) }}</p>
            <div class="flex gap-2 sm:col-span-4">
              <button class="btn-primary" :disabled="savingEdit">{{ savingEdit ? tt('Salvando…') : tt('Salvar') }}</button>
              <button type="button" class="btn-secondary" @click="editing = null">{{ tt('Cancelar') }}</button>
            </div>
           </form>
           <div v-else class="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p class="font-semibold">{{ ticket.name }}</p>
              <p class="text-sm text-ink-mute">
                {{ ticket.available > 0 ? tt('{a} de {b} disponíveis', { a: ticket.available, b: ticket.quantity }) : tt('Esgotado') }}
              </p>
            </div>
            <div class="flex flex-wrap items-center gap-3">
              <span class="text-lg font-bold">{{ formatMoney(ticket.current_price) }}</span>
              <span v-if="ticket.batches.length" class="rounded-full bg-sunken px-2 py-0.5 text-xs font-semibold text-ink-soft">
                {{ batchLabel(ticket) }}
              </span>
              <template v-if="registeredHere && !ended">
                <RouterLink v-if="myTicketIds.includes(ticket.id)" :to="{ name: 'my-registrations' }" class="btn-secondary">
                  {{ tt('✓ Você está inscrito') }}
                </RouterLink>
                <button v-else type="button" class="btn-secondary" disabled :title="tt('Você já tem inscrição neste evento')">{{ tt('Já inscrito no evento') }}</button>
              </template>
              <template v-else-if="ticket.available === 0 && !ended">
                <template v-if="waitingFor(ticket)">
                  <span class="rounded-full bg-sunken px-3 py-1 text-xs font-semibold text-ink-soft">
                    {{ tt('Na fila: {pos}º', { pos: waitingFor(ticket)!.position }) }}
                  </span>
                  <button type="button" class="btn-secondary" :disabled="waitBusy === ticket.id" @click="leaveQueue(ticket)">{{ tt('Sair da fila') }}</button>
                </template>
                <button v-else type="button" class="btn-primary" :disabled="waitBusy === ticket.id" @click="joinQueue(ticket)">
                  {{ waitBusy === ticket.id ? '…' : tt('Entrar na lista de espera') }}
                </button>
              </template>
              <button
                v-else
                class="btn-primary"
                :disabled="ended || busyTicket === ticket.id"
                @click="register(ticket)"
              >
                {{ ended ? tt('Encerrado') : busyTicket === ticket.id ? '…' : tt('Inscrever-se') }}
              </button>
              <button
                v-if="!ended && ticket.available > 0"
                type="button"
                class="btn-secondary"
                @click="toggleGroupForm(ticket)"
              >
                {{ tt('Comprar para o grupo') }}
              </button>
              <button v-if="isOwner" type="button" class="btn-secondary" @click="startEdit(ticket)">{{ tt('Editar ingresso') }}</button>
              <button v-if="isOwner && ticket.sold === 0" type="button" class="btn-secondary" @click="toggleBatches(ticket)">
                {{ tt('Preço por lote') }}
              </button>
            </div>
            <div v-if="batchesOpen === ticket.id" class="mt-3 w-full rounded-xl bg-sunken p-3">
              <p class="text-sm text-ink-soft">
                {{ tt('O 1º lote vale até esgotar a quantidade dele; depois o preço passa pro 2º, e assim por diante. A soma das quantidades precisa ser igual à quantidade total do ingresso ({n}).', { n: ticket.quantity }) }}
              </p>
              <div v-for="(row, i) in batchRows" :key="i" class="mt-2 flex items-end gap-2">
                <div>
                  <label class="label" :for="`batch-qty-${ticket.id}-${i}`">{{ tt('{n}º lote: quantidade', { n: i + 1 }) }}</label>
                  <input :id="`batch-qty-${ticket.id}-${i}`" v-model.number="row.quantity" class="input" type="number" min="1" />
                </div>
                <div>
                  <label class="label" :for="`batch-value-${ticket.id}-${i}`">{{ tt('Preço (R$)') }}</label>
                  <input :id="`batch-value-${ticket.id}-${i}`" v-model.number="row.value" class="input" type="number" min="0" step="0.01" />
                </div>
                <button type="button" class="btn-secondary" :disabled="batchRows.length <= 1" @click="removeBatchRow(i)">{{ tt('Remover') }}</button>
              </div>
              <ErrorMessage v-if="batchesError" :message="batchesError" class="mt-2" />
              <div class="mt-3 flex flex-wrap gap-2">
                <button type="button" class="btn-secondary" :disabled="batchRows.length >= 10" @click="addBatchRow">{{ tt('+ lote') }}</button>
                <button type="button" class="btn-primary" :disabled="batchesBusy" @click="saveBatches(ticket)">
                  {{ batchesBusy ? '…' : tt('Salvar lotes') }}
                </button>
                <button v-if="ticket.batches.length" type="button" class="btn-secondary" :disabled="batchesBusy" @click="clearBatches(ticket)">
                  {{ tt('Remover lotes (preço fixo)') }}
                </button>
                <button type="button" class="btn-secondary ml-auto" @click="batchesOpen = null">{{ tt('Fechar') }}</button>
              </div>
            </div>
            <form
              v-if="groupOpenTicket === ticket.id"
              class="mt-3 w-full rounded-xl bg-sunken p-3"
              @submit.prevent="submitGroup(ticket)"
            >
              <label class="label" :for="`group-emails-${ticket.id}`">
                {{ tt('E-mails dos amigos (um por linha ou separados por vírgula) — cada um precisa já ter conta no Sport Agora') }}
              </label>
              <textarea
                :id="`group-emails-${ticket.id}`"
                v-model="groupEmails"
                class="input mt-1 w-full"
                rows="3"
                :placeholder="tt('amiga@exemplo.com, amigo@exemplo.com')"
              />
              <ErrorMessage v-if="groupError" :message="groupError" class="mt-2" />
              <ul v-if="groupResults.length" class="mt-2 space-y-1 text-sm">
                <li v-for="r in groupResults" :key="r.email" :class="r.ok ? 'text-ink-soft' : 'text-red-700 dark:text-red-300'">
                  {{ r.email }}: {{ r.ok ? tt('vaga reservada ✓') : r.reason }}
                </li>
              </ul>
              <div class="mt-2 flex gap-2">
                <button class="btn-primary" :disabled="groupBusy">{{ groupBusy ? '…' : tt('Reservar vagas') }}</button>
                <button type="button" class="btn-secondary" @click="toggleGroupForm(ticket)">{{ tt('Fechar') }}</button>
              </div>
            </form>
           </div>
          </li>
        </ul>
       </aside>
      </div>
    </div>

    <section v-if="reviews && (reviews.count > 0 || myReview?.can_review)" class="mt-10" aria-labelledby="reviews-title">
      <h2 id="reviews-title" class="text-xl font-bold text-heading">
        {{ tt('Avaliações') }}
        <span v-if="reviews.average" class="ml-2 text-base font-semibold text-ink-soft">
          <span class="text-accent-500" aria-hidden="true">★</span> {{ reviews.average.toFixed(1) }} ({{ reviews.count }})
        </span>
      </h2>
      <form v-if="myReview?.can_review" class="card mt-3 space-y-3 p-4" @submit.prevent="submitReview">
        <p class="font-semibold">{{ myReview.rating ? tt('Sua avaliação') : tt('Você participou: avalie o evento') }}</p>
        <div class="flex gap-1" role="radiogroup" :aria-label="tt('Nota')">
          <button
            v-for="n in 5" :key="n" type="button" role="radio" :aria-checked="reviewForm.rating === n"
            :aria-label="tt('{n} estrela(s)', { n })"
            class="text-3xl leading-none" :class="n <= reviewForm.rating ? 'text-accent-500' : 'text-ink-mute'"
            @click="reviewForm.rating = n"
          >★</button>
        </div>
        <textarea v-model="reviewForm.comment" class="input" rows="3" maxlength="500" :placeholder="tt('Conte como foi (opcional)')" :aria-label="tt('Comentário')" />
        <ErrorMessage v-if="reviewError" :message="reviewError" />
        <div class="flex gap-2">
          <button class="btn-primary" :disabled="reviewBusy">{{ tt('Salvar avaliação') }}</button>
          <button v-if="myReview.rating" type="button" class="btn-secondary" :disabled="reviewBusy" @click="removeReview">{{ tt('Remover') }}</button>
        </div>
      </form>
      <ul class="mt-3 space-y-3">
        <li v-for="(r, i) in reviews.items" :key="i" class="card p-4">
          <p class="text-accent-500" :aria-label="`${r.rating} de 5 estrelas`">{{ stars(r.rating) }}</p>
          <p v-if="r.comment" class="mt-1 whitespace-pre-line text-ink-soft">{{ r.comment }}</p>
          <p class="mt-1 text-xs text-ink-mute">{{ r.author }} · {{ formatDateTime(r.created_at) }}</p>
        </li>
      </ul>
    </section>

    <section v-if="sponsors.length || isOwner" class="mt-10" aria-labelledby="sponsors-title">
      <h2 id="sponsors-title" class="text-xl font-bold text-heading">{{ tt('Patrocinadores') }}</h2>
      <ul class="mt-3 flex flex-wrap gap-3">
        <li v-for="s in sponsors" :key="s.id" class="card flex flex-col items-center gap-1 p-3">
          <a v-if="s.url" :href="s.url" target="_blank" rel="noopener sponsored" :title="s.name">
            <img :src="s.logo" :alt="s.name" class="h-16 w-32 rounded object-contain" loading="lazy" />
          </a>
          <img v-else :src="s.logo" :alt="s.name" class="h-16 w-32 rounded object-contain" loading="lazy" />
          <span class="text-xs text-ink-soft">{{ s.name }}</span>
          <button v-if="isOwner" type="button" class="text-xs text-red-600 underline" @click="removeSponsor(s)">{{ tt('Remover') }}</button>
        </li>
      </ul>
      <form v-if="isOwner" class="card mt-3 grid gap-2 p-4 sm:grid-cols-2" @submit.prevent="addSponsor">
        <input v-model="sponsorForm.name" class="input" maxlength="80" :placeholder="tt('Nome do patrocinador')" :aria-label="tt('Nome do patrocinador')" />
        <input v-model="sponsorForm.url" class="input" maxlength="300" :placeholder="tt('Link (https://...) opcional')" :aria-label="tt('Link do patrocinador')" />
        <label class="flex flex-col gap-1 text-sm sm:col-span-2">
          <span class="font-semibold text-heading">{{ tt('Logo do patrocinador') }} <span class="font-normal text-ink-mute">{{ tt('(imagem JPG, PNG ou WebP, até 5 MB; aparece na página do evento)') }}</span></span>
          <input type="file" accept="image/jpeg,image/png,image/webp" class="input !p-2" @change="sponsorFile = pickFile($event)" />
        </label>
        <button type="submit" class="btn-secondary" :disabled="extrasBusy">{{ tt('Adicionar patrocinador') }}</button>
      </form>
    </section>

    <section v-if="results.length || isOwner" class="mt-10" aria-labelledby="results-title">
      <h2 id="results-title" class="text-xl font-bold text-heading">{{ tt('Resultado') }}</h2>
      <ol v-if="results.length" class="card mt-3 divide-y divide-line">
        <li v-for="r in results" :key="r.position" class="flex items-center justify-between gap-3 px-4 py-2 text-sm">
          <span><strong class="mr-2 text-heading">{{ r.position }}º</strong>{{ r.name }}</span>
          <span class="text-ink-soft">{{ r.detail }}</span>
        </li>
      </ol>
      <form v-if="isOwner" class="card mt-3 space-y-2 p-4" @submit.prevent="saveResults">
        <label class="label" for="results-text">{{ tt('Classificação (um por linha, na ordem de chegada; use "Nome | tempo ou pontos")') }}</label>
        <textarea id="results-text" v-model="resultsText" class="input min-h-28" maxlength="40000" />
        <button type="submit" class="btn-secondary" :disabled="extrasBusy">{{ tt('Salvar resultado') }}</button>
      </form>
    </section>

    <section v-if="photos.length || (event && hasStarted(event.starts_at))" class="mt-10" aria-labelledby="gallery-title">
      <h2 id="gallery-title" class="text-xl font-bold text-heading">{{ tt('Fotos do evento') }}</h2>
      <div v-if="event && hasStarted(event.starts_at)" class="mt-2 flex flex-wrap items-center gap-3 text-sm text-ink-soft">
        <span>{{ tt('Quem fez check-in pode enviar fotos (o organizador aprova antes de aparecerem).') }}</span>
        <label class="btn-secondary cursor-pointer !px-4 !py-2">
          {{ tt('Enviar foto') }}
          <input type="file" class="sr-only" accept="image/jpeg,image/png,image/webp" @change="uploadPhoto" />
        </label>
      </div>
      <ErrorMessage v-if="extrasError" :message="extrasError" class="mt-2" />
      <p v-if="photoNotice" role="status" class="mt-2 rounded-xl bg-brand-soft px-3 py-2 text-sm text-heading">{{ photoNotice }}</p>
      <div v-if="isOwner && pendingPhotos.length" class="card mt-3 p-3">
        <h3 class="font-bold text-heading">{{ tt('Aguardando sua aprovação ({n})', { n: pendingPhotos.length }) }}</h3>
        <ul class="mt-2 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
          <li v-for="p in pendingPhotos" :key="p.id" class="space-y-1">
            <img :src="p.path" :alt="tt('Foto pendente')" class="aspect-[4/3] w-full rounded-xl object-cover" loading="lazy" />
            <p v-if="p.flagged" class="text-xs font-semibold text-danger">{{ tt('O robô marcou esta foto para revisão') }}</p>
            <div class="flex gap-1">
              <button type="button" class="btn-primary !px-3 !py-1 text-xs" :disabled="extrasBusy" @click="moderate(p, 'approve')">{{ tt('Aprovar') }}</button>
              <button type="button" class="btn-secondary !px-3 !py-1 text-xs" :disabled="extrasBusy" @click="moderate(p, 'reject')">{{ tt('Recusar') }}</button>
            </div>
          </li>
        </ul>
      </div>
      <ul class="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
        <li v-for="p in photos" :key="p.id" class="relative">
          <img :src="p.path" :alt="tt('Foto do evento')" class="aspect-[4/3] w-full rounded-xl object-cover" loading="lazy" />
          <button
            v-if="isOwner || auth.user?.id === p.user_id"
            type="button"
            class="absolute right-1 top-1 rounded-full bg-black/60 px-2 py-0.5 text-xs text-white"
            :aria-label="tt('Remover foto')"
            @click="removePhoto(p)"
          >✕</button>
          <button
            v-else
            type="button"
            class="absolute right-1 top-1 rounded-full bg-black/60 px-2 py-0.5 text-xs text-white"
            :aria-label="tt('Denunciar foto')"
            :title="tt('Denunciar foto')"
            @click="reportPhoto(p)"
          >⚑</button>
        </li>
      </ul>
    </section>

    <section class="mt-10" aria-labelledby="qa-title">
      <h2 id="qa-title" class="text-xl font-bold text-heading">{{ tt('Perguntas e respostas') }}</h2>
      <form class="card mt-3 flex flex-wrap gap-2 p-4" @submit.prevent="askQuestion">
        <input
          v-model="newQuestion"
          class="input flex-1"
          maxlength="300"
          :placeholder="tt('Tire sua dúvida sobre o evento')"
          :aria-label="tt('Sua pergunta')"
        />
        <button type="submit" class="btn-primary" :disabled="askBusy || !newQuestion.trim()">{{ tt('Perguntar') }}</button>
      </form>
      <ErrorMessage v-if="askError" :message="askError" class="mt-2" />
      <p v-if="questions.length === 0" class="mt-3 text-sm text-ink-mute">{{ tt('Nenhuma pergunta ainda. Seja o primeiro a perguntar.') }}</p>
      <ul class="mt-3 space-y-3">
        <li v-for="q in questions" :key="q.id" class="card p-4">
          <p class="font-medium text-heading">{{ q.question }}</p>
          <p class="text-xs text-ink-mute"><RouterLink :to="{ name: 'public-profile', params: { id: q.user_id } }" class="hover:underline">{{ q.asker_name }}</RouterLink> · {{ formatDateTime(q.created_at) }}</p>
          <p v-if="q.answer" class="mt-2 rounded-xl bg-sunken p-3 text-sm text-ink-soft">
            <strong>{{ tt('Resposta do organizador:') }}</strong> {{ q.answer }}
          </p>
          <form v-else-if="isOwner" class="mt-2 flex flex-wrap gap-2" @submit.prevent="sendAnswer(q)">
            <input v-model="answerDrafts[q.id]" class="input flex-1" maxlength="1000" :placeholder="tt('Responder…')" />
            <button type="submit" class="btn-secondary" :disabled="answerBusy === q.id">{{ tt('Responder') }}</button>
          </form>
        </li>
      </ul>
    </section>

    <section v-if="isOwner" id="gerenciar" class="card mt-10 scroll-mt-20 space-y-4 p-5">
      <h2 class="text-lg font-bold">{{ tt('Gerenciar evento') }}</h2>
      <div class="flex gap-2 border-b border-line pb-3" role="tablist" :aria-label="tt('Gerenciar evento')">
        <button
          v-for="t in ([['ingressos', tt('Ingressos')], ['cupons', tt('Cupons de desconto')]] as const)"
          :key="t[0]"
          type="button"
          role="tab"
          :aria-selected="manageTab === t[0]"
          class="rounded-full px-4 py-1.5 text-sm font-semibold transition"
          :class="manageTab === t[0] ? 'bg-brand-500 text-white' : 'text-ink-soft hover:bg-brand-soft'"
          @click="manageTab = t[0]"
        >{{ t[1] }}</button>
      </div>
      <form v-show="manageTab === 'ingressos'" class="grid gap-3 sm:grid-cols-4" @submit.prevent="addTicket">
        <div class="sm:col-span-2">
          <label class="label" for="t-name">{{ tt('Novo ingresso') }}</label>
          <input id="t-name" v-model="newTicket.name" class="input" maxlength="30" :placeholder="tt('Inteira')" required />
        </div>
        <div>
          <label class="label" for="t-value">{{ tt('Valor (R$)') }}</label>
          <input id="t-value" v-model.number="newTicket.value" class="input" type="number" min="0" step="0.01" required />
        </div>
        <div>
          <label class="label" for="t-qty">{{ tt('Quantidade') }}</label>
          <input id="t-qty" v-model.number="newTicket.quantity" class="input" type="number" min="1" max="100000" required />
        </div>
        <button class="btn-primary sm:col-span-4 sm:w-fit" :disabled="savingTicket">{{ tt('Adicionar ingresso') }}</button>
      </form>
      <div v-show="manageTab === 'cupons'">
        <h3 class="font-bold text-heading">{{ tt('Cupons de desconto') }}</h3>
        <p class="mt-1 text-xs text-ink-mute">{{ tt('Crie um código com desconto percentual ou em R$ para divulgar aos participantes.') }}</p>
        <form class="mt-2 grid gap-3 sm:grid-cols-6" @submit.prevent="addCoupon">
          <input v-model="couponForm.code" class="input uppercase" maxlength="20" :placeholder="tt('CÓDIGO')" :aria-label="tt('Código')" required />
          <select v-model="couponForm.kind" class="input" :aria-label="tt('Tipo de desconto')">
            <option value="percent">{{ tt('% desconto') }}</option>
            <option value="amount">{{ tt('R$ desconto') }}</option>
          </select>
          <input
            v-if="couponForm.kind === 'percent'"
            v-model.number="couponForm.percent"
            class="input"
            type="number"
            min="1"
            max="100"
            :aria-label="tt('Desconto (%)')"
            :title="tt('Desconto (%)')"
            required
          />
          <input
            v-else
            v-model.number="couponForm.amount_off"
            class="input"
            type="number"
            min="0.01"
            step="0.01"
            :placeholder="tt('Valor em R$')"
            :aria-label="tt('Desconto em R$')"
            :title="tt('Desconto em R$')"
            required
          />
          <input v-model.number="couponForm.max_uses" class="input" type="number" min="1" :placeholder="tt('Usos no total (ilimitado)')" :aria-label="tt('Limite de usos')" />
          <input v-model.number="couponForm.max_uses_per_user" class="input" type="number" min="1" :placeholder="tt('Usos por pessoa (ilimitado)')" :aria-label="tt('Limite de usos por pessoa')" />
          <input v-model="couponForm.expires" class="input" type="datetime-local" :aria-label="tt('Validade')" :title="tt('Validade (opcional)')" />
          <button class="btn-primary">{{ tt('Criar cupom') }}</button>
        </form>
        <ErrorMessage v-if="couponError" :message="couponError" class="mt-2" />
        <ul v-if="coupons.length" class="mt-3 space-y-1 text-sm">
          <li v-for="c in coupons" :key="c.id" class="flex items-center justify-between gap-3">
            <span :class="{ 'line-through opacity-60': !c.active }">
              <strong>{{ c.code }}</strong> · {{ c.percent != null ? `${c.percent}%` : `R$ ${c.amount_off}` }} ·
              {{ tt('· {n} uso(s)', { n: String(c.used) + (c.max_uses ? '/' + c.max_uses : '') }).replace(/^· /, '') }}
              <template v-if="c.max_uses_per_user"> {{ tt('· até {n} por pessoa', { n: c.max_uses_per_user }) }}</template>
              <template v-if="c.expires_at"> {{ tt('· até {date}', { date: formatDateTime(c.expires_at) }) }}</template>
            </span>
            <button v-if="c.active" type="button" class="underline text-ink-soft" @click="disableCoupon(c)">{{ tt('Desativar') }}</button>
          </li>
        </ul>
      </div>
      <form v-if="repeat.open" class="grid gap-3 rounded-xl border border-line p-4 sm:grid-cols-3" @submit.prevent="repeatEvent">
        <div>
          <label class="label" for="r-freq">{{ tt('Frequência') }}</label>
          <select id="r-freq" v-model="repeat.frequency" class="input">
            <option value="semanal">{{ tt('Toda semana') }}</option>
            <option value="quinzenal">{{ tt('A cada 2 semanas') }}</option>
            <option value="mensal">{{ tt('Todo mês') }}</option>
          </select>
        </div>
        <div>
          <label class="label" for="r-count">{{ tt('Quantas vezes (até 12)') }}</label>
          <input id="r-count" v-model.number="repeat.count" class="input" type="number" min="1" max="12" required />
        </div>
        <button class="btn-primary self-end" :disabled="repeating">{{ repeating ? tt('Criando…') : tt('Criar cópias') }}</button>
        <p class="text-xs text-ink-mute sm:col-span-3">
          {{ tt('Cria novos eventos nas próximas datas, com os mesmos dados e ingressos (sem inscrições e sem a imagem de capa). Cada cópia conta no limite de eventos do seu plano.') }}
        </p>
      </form>
      <div class="flex flex-wrap items-center gap-2 border-t border-line pt-4">
        <RouterLink :to="{ name: 'event-edit', params: { id: event.id } }" class="btn-primary">{{ tt('Editar evento') }}</RouterLink>
        <button type="button" class="btn-secondary" @click="repeat.open = !repeat.open">{{ tt('Repetir evento') }}</button>
        <button type="button" class="btn-secondary" :disabled="cloning" @click="cloneEvent">
          {{ cloning ? tt('Clonando…') : tt('Clonar evento') }}
        </button>
        <button class="btn-danger ml-auto" @click="removeEvent">{{ tt('Desativar evento') }}</button>
      </div>
      <p v-if="repeatMsg" role="status" class="rounded-xl bg-brand-soft px-4 py-3 text-sm font-medium text-heading">{{ repeatMsg }}</p>
    </section>

    <section v-if="!isOwner" class="mt-10 border-t border-line pt-6">
      <p v-if="reportMsg" role="status" class="rounded-xl bg-brand-soft px-3 py-2 text-sm font-medium text-heading">{{ reportMsg }}</p>
      <template v-else>
        <button type="button" class="text-sm text-ink-soft underline hover:text-heading" @click="startReport">{{ tt('Denunciar este evento') }}</button>
        <form v-if="reporting" class="card mt-4 max-w-lg space-y-3 p-5" @submit.prevent="sendReport">
          <ErrorMessage v-if="reportError" :message="reportError" />
          <div>
            <label class="label" for="rp-reason">{{ tt('Motivo') }}</label>
            <select id="rp-reason" v-model="report.reason" class="input">
              <option value="enganoso">{{ tt('Informações enganosas') }}</option>
              <option value="ilegal">{{ tt('Conteúdo ilegal') }}</option>
              <option value="ofensivo">{{ tt('Conteúdo ofensivo') }}</option>
              <option value="spam">{{ tt('Spam') }}</option>
              <option value="outro">{{ tt('Outro') }}</option>
            </select>
          </div>
          <div>
            <label class="label" for="rp-details">{{ tt('Detalhes (opcional)') }}</label>
            <textarea id="rp-details" v-model="report.details" class="input" rows="3" maxlength="500" />
          </div>
          <button class="btn-primary" :disabled="reportBusy">{{ reportBusy ? tt('Enviando…') : tt('Enviar denúncia') }}</button>
        </form>
      </template>
    </section>

    <!-- celular: botão de ação sempre à mão (lei de Fitts), só quando dá para se inscrever -->
    <div
      v-if="!isOwner && !ended && !registeredHere && tickets.length"
      class="fixed inset-x-0 bottom-0 z-20 flex items-center justify-between gap-3 border-t border-line bg-surface/95 px-4 py-3 shadow-[0_-4px_12px_rgba(0,0,0,0.15)] backdrop-blur lg:hidden"
    >
      <span class="text-sm font-bold">
        <template v-if="Math.min(...tickets.map((t) => Number(t.value))) > 0">
          <span class="text-xs font-medium text-ink-mute">{{ tt('a partir de') }} </span>{{ formatMoney(Math.min(...tickets.map((t) => Number(t.value)))) }}
        </template>
        <template v-else>{{ tt('Grátis') }}</template>
      </span>
      <a href="#ingressos" class="btn-primary !px-6 !py-3 !text-base">{{ tt('Ver ingressos') }}</a>
    </div>
  </article>
</template>
