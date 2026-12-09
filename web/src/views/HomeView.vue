<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { api, type EventPage, type Sport } from '@/api'
import EventCard from '@/components/EventCard.vue'
import ErrorMessage from '@/components/ErrorMessage.vue'

const PAGE_SIZE = 12

const sports = ref<Sport[]>([])
const page = ref<EventPage | null>(null)
const loading = ref(true)
const error = ref('')
const offset = ref(0)
const filters = reactive({ q: '', sportId: '', uf: '', city: '' })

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
    error.value = e instanceof Error ? e.message : 'Erro ao carregar eventos'
  } finally {
    loading.value = false
  }
}

// Mudou um filtro: volta para a primeira página (com um pequeno atraso enquanto digita).
let timer: ReturnType<typeof setTimeout> | undefined
watch(filters, () => {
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
  try {
    sports.value = await api.listSports()
  } catch {
    // o filtro de esporte é opcional: a lista funciona sem ele
  }
})
</script>

<template>
  <section>
    <h1 class="text-3xl font-extrabold tracking-tight">Eventos esportivos perto de você</h1>
    <p class="mt-1 text-slate-600">Encontre uma partida, corrida ou treino e garanta sua vaga.</p>

    <form class="card mt-6 grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-4" @submit.prevent>
      <div>
        <label class="label" for="q">Buscar</label>
        <input id="q" v-model="filters.q" class="input" type="search" placeholder="Nome do evento" />
      </div>
      <div>
        <label class="label" for="sport">Esporte</label>
        <select id="sport" v-model="filters.sportId" class="input">
          <option value="">Todos</option>
          <option v-for="sport in sports" :key="sport.id" :value="sport.id">{{ sport.name }}</option>
        </select>
      </div>
      <div>
        <label class="label" for="city">Cidade</label>
        <input id="city" v-model="filters.city" class="input" placeholder="Barueri" />
      </div>
      <div>
        <label class="label" for="uf">UF</label>
        <input id="uf" v-model="filters.uf" class="input uppercase" maxlength="2" placeholder="SP" />
      </div>
    </form>

    <ErrorMessage v-if="error" :message="error" class="mt-6" />
    <p v-else-if="loading && !page" class="mt-8 text-slate-500">Carregando…</p>

    <template v-else-if="page">
      <p v-if="page.items.length === 0" class="mt-8 rounded-xl border border-dashed border-slate-300 p-10 text-center text-slate-500">
        Nenhum evento encontrado. Tente mudar os filtros.
      </p>
      <div v-else class="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3" :class="{ 'opacity-60': loading }">
        <EventCard v-for="event in page.items" :key="event.id" :event="event" />
      </div>

      <nav v-if="totalPages > 1" class="mt-8 flex items-center justify-center gap-4 text-sm">
        <button class="btn-secondary" :disabled="currentPage === 1 || loading" @click="go(-1)">Anterior</button>
        <span class="text-slate-600">Página {{ currentPage }} de {{ totalPages }}</span>
        <button class="btn-secondary" :disabled="currentPage === totalPages || loading" @click="go(1)">Próxima</button>
      </nav>
    </template>
  </section>
</template>
