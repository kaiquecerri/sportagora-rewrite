<script setup lang="ts">
import { tt } from '@/lib/i18n'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { api, type EventPhoto, type Place, type PlaceMarker, type PlaceNear, type PlaceReviewSummary, type Sport } from '@/api'
import { confirmDialog } from '@/lib/confirm'
import { validateImageFile } from '@/lib/media'
import ErrorMessage from '@/components/ErrorMessage.vue'
import Pager from '@/components/Pager.vue'
import { useAuthStore } from '@/stores/auth'

// Pratique: mapa de locais esportivos (OpenStreetMap, sem chave de API).
// Carrega só o que está na tela: pinos da região visível + lista paginada dos mais próximos.
// Clicar num pino busca só aquele local.
const auth = useAuthStore()
const router = useRouter()

const PAGE = 10
const MIN_ZOOM = 9 // abaixo disso a região é grande demais: pedimos para aproximar
const sports = ref<Sport[]>([])
const sportId = ref<number | ''>('')
const error = ref('')
const info = ref('')
const mapEl = ref<HTMLDivElement | null>(null)
let map: L.Map | null = null
let layer: L.LayerGroup | null = null
let picker: L.CircleMarker | null = null

const markers = ref<PlaceMarker[]>([])
const items = ref<PlaceNear[]>([])
const total = ref(0)
const offset = ref(0)
const loading = ref(false)
const zoomedOut = ref(false)
const selected = ref<Place | null>(null)
const userPos = ref<[number, number] | null>(null)

// ---------- sugestão de local ----------
const suggesting = ref(false)
const form = reactive({ name: '', address: '', city: '', uf: '', description: '', sport_ids: [] as number[], lat: null as number | null, lng: null as number | null })
const busy = ref(false)
const formError = ref('')
const sent = ref('')

const dot = { radius: 9, color: '#ffffff', weight: 2, fillColor: '#D72638', fillOpacity: 0.95 }
const dotSelected = { radius: 12, color: '#0f172a', weight: 3, fillColor: '#FFC107', fillOpacity: 1 }

function area() {
  const b = map!.getBounds()
  const center = userPos.value ?? ([map!.getCenter().lat, map!.getCenter().lng] as [number, number])
  return {
    south: b.getSouth(), north: b.getNorth(), west: b.getWest(), east: b.getEast(),
    lat: center[0], lng: center[1],
    ...(sportId.value !== '' && { sport_id: sportId.value }),
  }
}

function draw() {
  if (!layer) return
  layer.clearLayers()
  for (const m of markers.value) {
    const isSel = selected.value?.id === m.id
    L.circleMarker([m.lat, m.lng], isSel ? dotSelected : dot)
      .bindTooltip(m.name)
      .on('click', () => void select(m.id))
      .addTo(layer)
  }
}

// Evita que uma resposta antiga (mapa já movido) sobrescreva a mais nova.
let ticket = 0
async function refresh(resetPage = true) {
  if (!map) return
  if (resetPage) offset.value = 0
  if (map.getZoom() < MIN_ZOOM) {
    zoomedOut.value = true
    markers.value = []
    items.value = []
    total.value = 0
    draw()
    return
  }
  zoomedOut.value = false
  const mine = ++ticket
  loading.value = true
  try {
    const a = area()
    const [pins, page] = await Promise.all([
      resetPage || markers.value.length === 0 ? api.placeMarkers(a) : Promise.resolve(markers.value),
      api.searchPlaces({ ...a, limit: PAGE, offset: offset.value }),
    ])
    if (mine !== ticket) return
    markers.value = pins
    items.value = page.items
    total.value = page.total
    error.value = ''
    draw()
  } catch (e) {
    if (mine === ticket) error.value = e instanceof Error ? e.message : tt('Erro ao carregar os locais')
  } finally {
    if (mine === ticket) loading.value = false
  }
}

let moveTimer: ReturnType<typeof setTimeout> | undefined
function onMove() {
  clearTimeout(moveTimer)
  moveTimer = setTimeout(() => void refresh(), 350)
}

async function select(id: number) {
  try {
    selected.value = await api.getPlace(id)
    void loadPlaceExtras(id)
    map?.panTo([selected.value.lat, selected.value.lng])
    draw()
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Não foi possível abrir o local')
  }
}

const placeReviews = ref<PlaceReviewSummary | null>(null)
const placePhotos = ref<EventPhoto[]>([])
const myRating = ref(5)
const myComment = ref('')
const placeMsg = ref('')

async function loadPlaceExtras(id: number) {
  ;[placeReviews.value, placePhotos.value] = await Promise.all([
    api.placeReviews(id).catch(() => null),
    api.placePhotos(id).catch(() => []),
  ])
}

async function sendPlaceReview() {
  if (!selected.value) return
  if (!auth.isLoggedIn) return void router.push({ name: 'login', query: { redirect: '/pratique' } })
  placeMsg.value = ''
  try {
    await api.reviewPlace(selected.value.id, myRating.value, myComment.value.trim())
    myComment.value = ''
    await loadPlaceExtras(selected.value.id)
  } catch (e) {
    placeMsg.value = e instanceof Error ? e.message : tt('Não foi possível avaliar')
  }
}

async function reportPlacePhoto(p: EventPhoto) {
  if (!auth.isLoggedIn) return void router.push({ name: 'login', query: { redirect: '/pratique' } })
  const ok = await confirmDialog({ title: tt('Denunciar foto'), message: tt('Denunciar esta foto como imprópria? Várias denúncias a tiram do ar.'), confirmText: tt('Denunciar'), danger: true })
  if (!ok || !selected.value) return
  try {
    await api.reportPlacePhoto(p.id)
    placeMsg.value = tt('Denúncia enviada. Obrigado!')
    await loadPlaceExtras(selected.value.id)
  } catch (err) {
    placeMsg.value = err instanceof Error ? err.message : tt('Não foi possível denunciar')
  }
}

async function sendPlacePhoto(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file || !selected.value) return
  if (!auth.isLoggedIn) return void router.push({ name: 'login', query: { redirect: '/pratique' } })
  const problem = validateImageFile(file)
  if (problem) {
    placeMsg.value = problem
    return
  }
  placeMsg.value = ''
  try {
    const created = await api.addPlacePhoto(selected.value.id, file)
    if (created.status === 'pendente') placeMsg.value = tt('Foto enviada! Ela aparece depois de uma revisão rápida.')
    await loadPlaceExtras(selected.value.id)
  } catch (err) {
    placeMsg.value = err instanceof Error ? err.message : tt('Não foi possível enviar a foto')
  }
}

function clearSelection() {
  selected.value = null
  draw()
}

function go(next: number) {
  offset.value = next
  void refresh(false)
}

let me: L.CircleMarker | null = null
const locating = ref(false)

function locate() {
  error.value = ''
  info.value = ''
  if (!navigator.geolocation) {
    error.value = tt('Seu navegador não oferece localização. Use a busca no mapa.')
    return
  }
  locating.value = true
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      locating.value = false
      const at: [number, number] = [pos.coords.latitude, pos.coords.longitude]
      userPos.value = at
      me?.remove()
      me = L.circleMarker(at, { radius: 9, color: '#fff', weight: 3, fillColor: '#2563eb', fillOpacity: 1 })
        .bindTooltip(tt('Você está aqui'))
        .addTo(map!)
      selected.value = null
      map?.setView(at, 13) // o moveend recarrega só os locais dessa região
    },
    (err) => {
      locating.value = false
      error.value =
        err.code === err.PERMISSION_DENIED
          ? tt('A localização está bloqueada. Libere o acesso à localização para este site nas configurações do navegador (cadeado ao lado do endereço) e tente de novo.')
          : err.code === err.TIMEOUT
            ? tt('Demorou demais para obter sua localização. Tente de novo (ative o GPS/Wi-Fi do aparelho).')
            : tt('Não foi possível obter sua localização agora.')
    },
    { enableHighAccuracy: false, timeout: 15000, maximumAge: 60000 },
  )
}

function startSuggest() {
  if (!auth.isLoggedIn) {
    void router.push({ name: 'login', query: { redirect: '/pratique' } })
    return
  }
  suggesting.value = !suggesting.value
}

async function submit() {
  formError.value = ''
  if (form.lat === null || form.lng === null) {
    formError.value = tt('Clique no mapa para marcar o local.')
    return
  }
  busy.value = true
  try {
    await api.suggestPlace({
      name: form.name, address: form.address, city: form.city, uf: form.uf,
      description: form.description || undefined, sport_ids: form.sport_ids, lat: form.lat, lng: form.lng,
    })
    sent.value = tt('Sugestão enviada! Depois de analisada pela equipe, o local aparece no mapa.')
    suggesting.value = false
    Object.assign(form, { name: '', address: '', city: '', uf: '', description: '', sport_ids: [], lat: null, lng: null })
    picker?.remove()
    picker = null
  } catch (e) {
    formError.value = e instanceof Error ? e.message : tt('Não foi possível enviar')
  } finally {
    busy.value = false
  }
}

onMounted(async () => {
  map = L.map(mapEl.value!).setView([-23.55, -46.65], 11)
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
  }).addTo(map)
  layer = L.layerGroup().addTo(map)
  map.on('moveend', onMove)
  map.on('click', (e: L.LeafletMouseEvent) => {
    if (!suggesting.value) return
    form.lat = Number(e.latlng.lat.toFixed(6))
    form.lng = Number(e.latlng.lng.toFixed(6))
    picker?.remove()
    picker = L.circleMarker(e.latlng, { ...dot, fillColor: '#FFC107', color: '#0f172a' }).addTo(map!)
  })
  sports.value = await api.listSports().catch(() => [])
  await refresh()
})
onBeforeUnmount(() => {
  clearTimeout(moveTimer)
  map?.remove()
})
// trocar o esporte filtra a região que já está na tela (não move o mapa)
watch(sportId, () => {
  selected.value = null
  void refresh()
})

const sportName = () => { const n = sports.value.find((s) => s.id === sportId.value)?.name; return n ? tt(n) : undefined }
</script>

<template>
  <section>
    <div>
      <h1 class="text-2xl font-extrabold text-heading">{{ tt('Pratique') }}</h1>
      <p class="text-sm text-ink-soft">{{ tt('Encontre quadras, parques e pistas para praticar seu esporte.') }}</p>
    </div>
    <!-- faixa única acima do mapa: esporte à esquerda, ações à direita -->
    <div class="mt-4 flex flex-wrap items-center gap-2 rounded-2xl border border-line bg-surface p-2 shadow-sm">
      <select v-model="sportId" class="input w-full sm:w-64" :aria-label="tt('Filtrar por esporte')">
        <option value="">{{ tt('Todos os esportes') }}</option>
        <option v-for="s in sports" :key="s.id" :value="s.id">{{ tt(s.name) }}</option>
      </select>
      <div class="flex flex-wrap gap-2 sm:ml-auto">
        <button type="button" class="btn-secondary" :title="tt('Mostra os locais mais próximos da sua posição')" :disabled="locating" @click="locate">{{ locating ? tt('Localizando…') : tt('📍 Perto de mim') }}</button>
        <button type="button" class="btn-primary" :title="tt('Indique no mapa uma quadra, parque ou pista que ainda não está aqui')" @click="startSuggest">{{ suggesting ? tt('Cancelar') : tt('Sugerir um local') }}</button>
      </div>
    </div>

    <ErrorMessage v-if="error" :message="error" class="mt-4" />
    <p v-if="sent" role="status" class="mt-4 rounded-xl bg-brand-soft px-4 py-3 text-sm font-medium text-heading">{{ sent }}</p>

    <div ref="mapEl" class="relative z-0 mt-4 h-[55vh] min-h-[22rem] w-full overflow-hidden rounded-2xl border border-line" role="application" :aria-label="tt('Mapa de locais esportivos')" />
    <p class="mt-1 text-xs text-ink-mute">{{ tt('Dados dos locais:') }} © <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer" class="underline">{{ tt('colaboradores do OpenStreetMap') }}</a></p>

    <form v-if="suggesting" class="card mt-4 space-y-4 p-5" @submit.prevent="submit">
      <h2 class="text-lg font-bold">{{ tt('Sugerir um local') }}</h2>
      <p class="text-sm text-ink-soft">
        {{ tt('1) Clique no mapa para marcar o ponto exato') }}
        <span v-if="form.lat !== null" class="font-semibold text-heading">{{ tt('(marcado: {lat}, {lng})', { lat: form.lat, lng: form.lng }) }}</span>{{ tt('. 2) Preencha os dados abaixo.') }}
      </p>
      <ErrorMessage v-if="formError" :message="formError" />
      <div class="grid gap-3 sm:grid-cols-2">
        <div><label class="label" for="pl-name">{{ tt('Nome do local') }}</label><input id="pl-name" v-model="form.name" class="input" minlength="2" maxlength="80" required /></div>
        <div><label class="label" for="pl-addr">{{ tt('Endereço') }}</label><input id="pl-addr" v-model="form.address" class="input" minlength="3" maxlength="200" required /></div>
        <div><label class="label" for="pl-city">{{ tt('Cidade') }}</label><input id="pl-city" v-model="form.city" class="input" minlength="2" maxlength="80" required /></div>
        <div><label class="label" for="pl-uf">{{ tt('UF') }}</label><input id="pl-uf" v-model="form.uf" class="input sm:max-w-24" minlength="2" maxlength="2" required /></div>
      </div>
      <fieldset>
        <legend class="label">{{ tt('Esportes praticados') }}</legend>
        <div class="flex flex-wrap gap-3">
          <label v-for="s in sports" :key="s.id" class="flex items-center gap-1 text-sm">
            <input v-model="form.sport_ids" type="checkbox" :value="s.id" class="accent-brand-500" /> {{ tt(s.name) }}
          </label>
        </div>
      </fieldset>
      <div><label class="label" for="pl-desc">{{ tt('Descrição (opcional)') }}</label><textarea id="pl-desc" v-model="form.description" class="input" rows="2" maxlength="500" /></div>
      <button class="btn-primary" :disabled="busy || form.sport_ids.length === 0">{{ busy ? tt('Enviando…') : tt('Enviar sugestão') }}</button>
    </form>

    <!-- local escolhido no mapa: só ele -->
    <div v-if="selected" class="mt-6">
      <div class="flex items-center justify-between gap-3">
        <h2 class="text-lg font-bold text-heading">{{ tt('Local selecionado') }}</h2>
        <button type="button" class="btn-secondary" @click="clearSelection">{{ tt('← Ver locais da região') }}</button>
      </div>
      <article class="card mt-3 p-4">
        <p class="text-lg font-bold text-heading">{{ selected.name }}</p>
        <p class="text-sm text-ink-soft">{{ selected.address }} · {{ selected.city }}/{{ selected.uf }}</p>
        <p class="mt-2 flex flex-wrap gap-1 text-xs">
          <span v-for="s in selected.sports" :key="s.id" class="rounded-full bg-accent-400 px-2 py-0.5 font-bold text-slate-900">{{ tt(s.name) }}</span>
        </p>
        <p v-if="selected.description" class="mt-2 text-sm">{{ selected.description }}</p>
        <a
          :href="`https://www.openstreetmap.org/directions?to=${selected.lat}%2C${selected.lng}`"
          target="_blank" rel="noopener noreferrer" class="btn-primary mt-3"
        >{{ tt('Como chegar') }}</a>

        <h3 class="mt-5 font-bold text-heading">
          {{ tt('Avaliações') }}
          <span v-if="placeReviews?.average" class="text-sm font-normal text-ink-soft">
            · ★ {{ placeReviews.average }} ({{ placeReviews.count }})
          </span>
        </h3>
        <ul v-if="placeReviews?.items.length" class="mt-2 space-y-1 text-sm">
          <li v-for="(r, i) in placeReviews.items.slice(0, 5)" :key="i">
            <strong>{{ r.author }}</strong> · ★ {{ r.rating }}<span v-if="r.comment"> — {{ r.comment }}</span>
          </li>
        </ul>
        <p v-else class="mt-1 text-sm text-ink-mute">{{ tt('Ninguém avaliou ainda.') }}</p>
        <form class="mt-3 flex flex-wrap items-center gap-2" @submit.prevent="sendPlaceReview">
          <select v-model.number="myRating" class="input w-auto" :aria-label="tt('Nota')">
            <option v-for="n in [5, 4, 3, 2, 1]" :key="n" :value="n">{{ n }} ★</option>
          </select>
          <input v-model="myComment" class="input min-w-0 flex-1" maxlength="500" :placeholder="tt('Comentário (opcional)')" :aria-label="tt('Comentário')" />
          <button type="submit" class="btn-secondary">{{ tt('Avaliar') }}</button>
        </form>

        <h3 class="mt-5 font-bold text-heading">{{ tt('Fotos') }}</h3>
        <ul v-if="placePhotos.length" class="mt-2 grid grid-cols-2 gap-2 sm:grid-cols-3">
          <li v-for="p in placePhotos" :key="p.id" class="relative">
            <img :src="p.path" :alt="tt('Foto do local')" class="aspect-[4/3] w-full rounded-xl object-cover" loading="lazy" />
            <button
              v-if="auth.user?.id !== p.user_id"
              type="button"
              class="absolute right-1 top-1 rounded-full bg-black/60 px-2 py-0.5 text-xs text-white"
              :aria-label="tt('Denunciar foto')"
              :title="tt('Denunciar foto')"
              @click="reportPlacePhoto(p)"
            >⚑</button>
          </li>
        </ul>
        <label class="btn-secondary mt-3 inline-flex cursor-pointer !px-4 !py-2 text-sm">
          {{ tt('Enviar foto') }}
          <input type="file" class="sr-only" accept="image/jpeg,image/png,image/webp" @change="sendPlacePhoto" />
        </label>
        <ErrorMessage v-if="placeMsg" :message="placeMsg" class="mt-2" />
      </article>
    </div>

    <!-- locais da região visível, do mais perto para o mais longe, de 10 em 10 -->
    <div v-else class="mt-6" :aria-busy="loading">
      <p v-if="zoomedOut" class="rounded-2xl border-2 border-dashed border-line-strong p-8 text-center text-ink-mute">
        {{ tt('Aproxime o mapa para ver os locais da região, ou toque em') }} <strong>{{ tt('Perto de mim') }}</strong>.
      </p>
      <template v-else>
        <h2 class="text-lg font-bold text-heading">
          {{ total === 1 ? tt('1 local nesta região') : tt('{n} locais nesta região', { n: total }) }}<template v-if="sportName()"> · {{ sportName() }}</template>
          <span v-if="userPos" class="text-sm font-medium text-ink-mute">{{ tt('· mais perto de você primeiro') }}</span>
        </h2>
        <ul class="mt-3 grid gap-3 sm:grid-cols-2" :class="{ 'opacity-60': loading }">
          <li v-for="p in items" :key="p.id" class="card p-4">
            <button type="button" class="text-left" @click="select(p.id)">
              <span class="block font-bold text-heading hover:underline">{{ p.name }}</span>
            </button>
            <p class="text-sm text-ink-soft">{{ p.address }} · {{ p.city }}/{{ p.uf }}</p>
            <p v-if="userPos && p.distance_km !== null" class="text-xs font-semibold text-ink-mute">{{ tt('a {km} km de você', { km: p.distance_km }) }}</p>
            <p class="mt-1 flex flex-wrap gap-1 text-xs">
              <span v-for="s in p.sports" :key="s.id" class="rounded-full bg-accent-400 px-2 py-0.5 font-bold text-slate-900">{{ tt(s.name) }}</span>
            </p>
          </li>
        </ul>
        <p v-if="!loading && items.length === 0 && !error" class="mt-4 text-center text-ink-mute">
          {{ tt('Nenhum local') }}<template v-if="sportName()"> {{ tt('de {sport}', { sport: sportName() }) }}</template> {{ tt('nesta região. Afaste o mapa ou') }}
          <button type="button" class="font-semibold text-heading underline" @click="startSuggest">{{ tt('sugira um local') }}</button>.
          <RouterLink :to="{ name: 'home' }" class="underline">{{ tt('Ver eventos') }}</RouterLink>
        </p>
        <Pager :total="total" :limit="PAGE" :offset="offset" @go="go" />
      </template>
    </div>
  </section>
</template>
