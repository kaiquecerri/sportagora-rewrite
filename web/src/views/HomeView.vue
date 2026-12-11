<script setup lang="ts">
import { t, tt } from '@/lib/i18n'
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { api, type EventItem, type EventPage, type SavedSearch, type Sport } from '@/api'
import EventCard from '@/components/EventCard.vue'
import ErrorMessage from '@/components/ErrorMessage.vue'
import { formatDateTime } from '@/lib/format'
import EventBanner from '@/components/EventBanner.vue'
import { sportIconSrc } from '@/lib/media'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()

const PAGE_SIZE = 12

const sports = ref<Sport[]>([])
const page = ref<EventPage | null>(null)
const loading = ref(true)
const error = ref('')
const offset = ref(0)
const route = useRoute()
// Lembra a cidade e a UF da última busca: quem mora num lugar procura quase sempre nele.
const savedPlace = (() => {
  try {
    return JSON.parse(localStorage.getItem('sportagora.place') ?? '{}') as { city?: string; uf?: string }
  } catch {
    return {}
  }
})()
const filters = reactive({ q: String(route.query.q ?? ''), sportId: '', uf: savedPlace.uf ?? '', city: savedPlace.city ?? '' })

// Destaques do topo: os próximos eventos que têm imagem de capa (ou, na falta, os primeiros).
const featured = ref<EventItem[]>([])
const featuredLoaded = ref(false)
const slide = ref(0)
let slideTimer: ReturnType<typeof setInterval> | undefined

const hasFilters = computed(() => !!(filters.q || filters.sportId || filters.uf || filters.city))
function clearFilters() {
  Object.assign(filters, { q: '', sportId: '', uf: '', city: '' })
}

function pickSport(id: number | '') {
  filters.sportId = String(id)
}

function startSlides() {
  clearInterval(slideTimer)
  slideTimer = setInterval(() => {
  if (featured.value.length > 1) slide.value = (slide.value + 1) % featured.value.length
  }, 6000)
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    page.value = await api.listEvents({
      q: filters.q.trim() || undefined,
      sport_id: filters.sportId ? Number(filters.sportId) : undefined,
      uf: filters.uf.trim().toUpperCase() || undefined,
      city: filters.city.trim() || undefined,
      limit: PAGE_SIZE,
      offset: offset.value,
    })
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Erro ao carregar eventos')
  } finally {
    loading.value = false
  }
}

// A busca do cabeçalho troca ?q=: aplica sem recarregar a página.
watch(
  () => route.query.q,
  (q) => {
    filters.q = String(q ?? '')
  },
)

async function loadFeatured() {
  try {
    const upcoming = await api.listEvents({ limit: 8 })
    const withBanner = upcoming.items.filter((e) => e.banner)
    // sem capa real o destaque vira só texto: a silhueta genérica não vende o evento
    featured.value = withBanner.slice(0, 5)
  } catch {
    // o destaque é opcional
  } finally {
    featuredLoaded.value = true
  }
}

onBeforeUnmount(() => clearInterval(slideTimer))

// Mudou um filtro: volta para a primeira página (com um pequeno atraso enquanto digita).
let timer: ReturnType<typeof setTimeout> | undefined
watch(filters, () => {
  try {
    localStorage.setItem('sportagora.place', JSON.stringify({ city: filters.city, uf: filters.uf }))
  } catch {
    // sem armazenamento: só não lembra
  }
  clearTimeout(timer)
  timer = setTimeout(() => {
    offset.value = 0
    void load()
  }, 300)
})

const totalPages = computed(() => (page.value ? Math.max(1, Math.ceil(page.value.total / PAGE_SIZE)) : 1))
const currentPage = computed(() => Math.floor(offset.value / PAGE_SIZE) + 1)

function go(delta: number) {
  offset.value = Math.max(0, offset.value + delta * PAGE_SIZE)
  void load()
}

onMounted(async () => {
  void load()
  void loadFeatured()
  startSlides()
  try {
    sports.value = await api.listSports()
  } catch {
    // o filtro de esporte é opcional: a lista funciona sem ele
  }
  if (auth.isLoggedIn) void loadSavedSearches()
})

// ---------- busca salva ----------
const savedSearches = ref<SavedSearch[]>([])
const savingSearch = ref(false)
const savedSearchError = ref('')

async function loadSavedSearches() {
  savedSearches.value = await api.listSavedSearches().catch(() => [])
}

async function saveCurrentSearch() {
  savedSearchError.value = ''
  savingSearch.value = true
  try {
    await api.createSavedSearch({
      sport_id: filters.sportId ? Number(filters.sportId) : undefined,
      uf: filters.uf.trim() || undefined,
      city: filters.city.trim() || undefined,
      q: filters.q.trim() || undefined,
    })
    await loadSavedSearches()
  } catch (e) {
    savedSearchError.value = e instanceof Error ? e.message : tt('Não foi possível salvar a busca')
  } finally {
    savingSearch.value = false
  }
}

async function removeSavedSearch(id: number) {
  await api.deleteSavedSearch(id)
  savedSearches.value = savedSearches.value.filter((s) => s.id !== id)
}

function describeSavedSearch(s: SavedSearch): string {
  const sport = sports.value.find((sp) => sp.id === s.sport_id)
  const parts = [(sport ? tt(sport.name) : null), s.city, s.uf, s.q ? `"${s.q}"` : null].filter(Boolean)
  return parts.join(' · ') || tt('Qualquer evento')
}
</script>

<template>
  <section>
    <h1 class="sr-only">{{ tt('Sport Agora: eventos esportivos perto de você') }}</h1>
    <!-- Destaques -->
    <div
      v-if="featured.length"
      class="relative overflow-hidden rounded-3xl bg-gradient-to-br from-brand-700 to-brand-400 shadow-lg"
    >
      <RouterLink
        v-for="(event, i) in featured"
        v-show="i === slide"
        :key="event.id"
        :to="{ name: 'event', params: { id: event.id } }"
        class="relative block h-56 sm:h-80"
      >
        <EventBanner :event="event" big class="absolute inset-0 h-full w-full" />
        <div class="absolute inset-0 bg-gradient-to-t from-black/70 via-black/10 to-transparent" />
        <div class="absolute bottom-0 p-5 text-white sm:p-8">
          <span class="rounded-full bg-accent-400 px-3 py-1 text-xs font-bold text-slate-900">{{ tt(event.sport.name) }}</span>
          <h2 class="mt-2 text-2xl font-extrabold drop-shadow sm:text-4xl">{{ event.title }}</h2>
          <p class="mt-1 text-sm first-letter:uppercase text-white/90">
            {{ formatDateTime(event.starts_at) }} · {{ event.address.city }}/{{ event.address.uf }}
          </p>
        </div>
      </RouterLink>
      <div v-if="featured.length > 1" class="absolute bottom-3 right-4 flex gap-2">
        <button
          v-for="(event, i) in featured"
          :key="event.id"
          type="button"
          :aria-label="tt('Destaque {n}', { n: i + 1 })"
          class="h-2.5 w-2.5 rounded-full"
          :class="i === slide ? 'bg-accent-400' : 'bg-white/60'"
          @click="((slide = i), startSlides())"
        />
      </div>
    </div>
    <!-- reserva a altura do destaque enquanto carrega: evita o conteúdo "pular" -->
    <div v-else-if="!featuredLoaded" class="h-56 animate-pulse rounded-3xl bg-sunken sm:h-80" aria-hidden="true" />
    <div v-else class="rounded-3xl bg-gradient-to-br from-brand-700 to-brand-400 p-8 text-white shadow-lg sm:p-12">
      <p class="text-3xl font-extrabold tracking-tight sm:text-5xl" aria-hidden="true">{{ t('home.hero_title') }}</p>
      <p class="mt-2 text-white/90">{{ t('home.hero_sub') }}</p>
    </div>

    <!-- Filtro rápido por esporte -->
    <h2 class="mt-10 text-2xl font-extrabold text-heading">{{ t('home.choose_sport') }}</h2>
    <div class="mt-4 flex gap-5 overflow-x-auto pb-3 [mask-image:linear-gradient(to_right,black_94%,transparent)] sm:[mask-image:none]" role="group" :aria-label="tt('Filtro rápido por esporte')">
      <button
        type="button"
        class="flex w-24 shrink-0 flex-col items-center gap-2 text-sm font-bold"
        :aria-pressed="filters.sportId === ''"
        @click="pickSport('')"
      >
        <span
          class="grid h-20 w-20 place-items-center rounded-full border-4 bg-surface text-2xl shadow transition hover:scale-105"
          :class="filters.sportId === '' ? 'border-brand-500' : 'border-transparent'"
        >★</span>
        {{ t('home.all') }}
      </button>
      <button
        v-for="sport in sports"
        :key="sport.id"
        type="button"
        class="flex w-24 shrink-0 flex-col items-center gap-2 text-center text-sm font-bold"
        :aria-pressed="filters.sportId === String(sport.id)"
        @click="pickSport(sport.id)"
      >
        <span
          class="grid h-20 w-20 place-items-center overflow-hidden rounded-full border-4 bg-surface shadow transition hover:scale-105"
          :class="filters.sportId === String(sport.id) ? 'border-brand-500' : 'border-transparent'"
        >
          <img v-if="sportIconSrc(sport)" :src="sportIconSrc(sport)!" alt="" class="h-full w-full object-cover" />
          <span v-else class="text-xl">🏅</span>
        </span>
        {{ tt(sport.name) }}
      </button>
    </div>

    <!-- Filtros -->
    <form class="card mt-6 grid gap-3 p-4 sm:grid-cols-[2fr_1.5fr_5rem_auto] sm:items-end" @submit.prevent>
      <div>
        <label class="label" for="q">{{ t('home.search') }}</label>
        <input id="q" v-model="filters.q" class="input" type="search" :placeholder="t('home.event_name')" />
      </div>
      <div>
        <label class="label" for="city">{{ t('home.city') }}</label>
        <input id="city" v-model="filters.city" class="input" :placeholder="tt('Ex.: Barueri')" />
      </div>
      <div>
        <label class="label" for="uf">{{ t('home.state') }}</label>
        <input id="uf" v-model="filters.uf" class="input uppercase" maxlength="2" placeholder="SP" />
      </div>
      <button v-if="hasFilters" type="button" class="btn-secondary" @click="clearFilters">{{ t('home.clear') }}</button>
      <button
        v-if="hasFilters && auth.isLoggedIn"
        type="button"
        class="inline-flex items-center gap-1.5 justify-self-start text-sm font-medium text-ink-soft underline-offset-4 transition hover:text-heading hover:underline disabled:opacity-50 sm:col-span-full"
        :disabled="savingSearch"
        :title="tt('Receba um aviso quando surgir um evento com estes filtros')"
        @click="saveCurrentSearch"
      >
        <svg viewBox="0 0 24 24" class="h-4 w-4" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 8a6 6 0 1 1 12 0c0 7 3 9 3 9H3s3-2 3-9M10.3 21a1.94 1.94 0 0 0 3.4 0" /></svg>
        {{ t('home.save_search') }}
      </button>
    </form>
    <ErrorMessage v-if="savedSearchError" :message="savedSearchError" class="mt-2" />

    <div v-if="auth.isLoggedIn && savedSearches.length" class="mt-4 flex flex-wrap gap-2">
      <span v-for="s in savedSearches" :key="s.id" class="inline-flex items-center gap-2 rounded-full bg-sunken px-3 py-1 text-xs font-medium text-ink-soft">
        🔔 {{ describeSavedSearch(s) }}
        <button type="button" class="text-ink-mute hover:text-red-600" :title="tt('Remover')" @click="removeSavedSearch(s.id)">✕</button>
      </span>
    </div>

    <h2 class="mt-10 flex flex-wrap items-baseline gap-3 text-2xl font-extrabold text-heading">
      {{ t('home.upcoming') }}
      <span v-if="page" class="text-sm font-medium text-ink-mute">{{ page.total }} {{ page.total === 1 ? t('home.event_one') : t('home.event_many') }}</span>
    </h2>
    <ErrorMessage v-if="error" :message="error" class="mt-4" />
    <div v-else-if="loading && !page" class="mt-4 grid gap-6 sm:grid-cols-2 lg:grid-cols-3" aria-busy="true">
      <div v-for="n in PAGE_SIZE" :key="n" class="card animate-pulse overflow-hidden">
        <div class="aspect-video bg-sunken" />
        <div class="h-[10.5rem] p-4"><div class="h-5 w-3/4 rounded bg-sunken" /></div>
      </div>
    </div>

    <template v-else-if="page">
      <p v-if="page.items.length === 0" class="mt-6 rounded-2xl border-2 border-dashed border-line bg-surface p-10 text-center text-ink-mute">
        <span class="block text-lg font-bold text-ink-soft">{{ t('home.none') }}</span>
        <span class="mt-1 block">{{ t('home.try_other') }}</span>
        <button v-if="hasFilters" type="button" class="btn-primary mt-4" @click="clearFilters">{{ t('home.clear') }}</button>
      </p>
      <div v-else class="mt-4 grid gap-6 sm:grid-cols-2 lg:grid-cols-3" :class="{ 'opacity-60': loading }">
        <EventCard v-for="event in page.items" :key="event.id" :event="event" />
      </div>

      <nav v-if="totalPages > 1" class="mt-8 flex items-center justify-center gap-4 text-sm">
        <button class="btn-secondary" :disabled="currentPage === 1 || loading" @click="go(-1)">{{ t('common.prev') }}</button>
        <span class="font-medium text-ink-soft">{{ t('pager.status', { p: currentPage, n: totalPages, total: page.total }) }}</span>
        <button class="btn-secondary" :disabled="currentPage === totalPages || loading" @click="go(1)">{{ t('common.next') }}</button>
      </nav>
    </template>
  </section>
</template>
