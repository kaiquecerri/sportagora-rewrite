<script setup lang="ts">
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { api, type Place, type Sport } from '@/api'
import ErrorMessage from '@/components/ErrorMessage.vue'
import { useAuthStore } from '@/stores/auth'

// Pratique: mapa de locais esportivos (OpenStreetMap, sem chave de API).
const auth = useAuthStore()
const router = useRouter()

const places = ref<Place[]>([])
const sports = ref<Sport[]>([])
const sportId = ref<number | ''>('')
const error = ref('')
const mapEl = ref<HTMLDivElement | null>(null)
let map: L.Map | null = null
let layer: L.LayerGroup | null = null
let picker: L.CircleMarker | null = null

// ---------- sugestão de local ----------
const suggesting = ref(false)
const form = reactive({ name: '', address: '', city: '', uf: '', description: '', sport_ids: [] as number[], lat: null as number | null, lng: null as number | null })
const busy = ref(false)
const formError = ref('')
const sent = ref('')

const dot = { radius: 9, color: '#ffffff', weight: 2, fillColor: '#D72638', fillOpacity: 0.95 }

function draw() {
  if (!map || !layer) return
  layer.clearLayers()
  for (const p of places.value) {
    const el = document.createElement('div')
    const title = document.createElement('strong')
    title.textContent = p.name
    const addr = document.createElement('div')
    addr.textContent = `${p.address} · ${p.city}/${p.uf}`
    const sp = document.createElement('div')
    sp.textContent = p.sports.map((s) => s.name).join(', ')
    el.append(title, addr, sp)
    L.circleMarker([p.lat, p.lng], dot).bindPopup(el).addTo(layer)
  }
  if (places.value.length) {
    map.fitBounds(L.latLngBounds(places.value.map((p) => [p.lat, p.lng] as [number, number])).pad(0.2), { maxZoom: 14 })
  }
}

async function load() {
  try {
    places.value = await api.listPlaces(sportId.value === '' ? undefined : sportId.value)
    draw()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Erro ao carregar os locais'
  }
}

let me: L.CircleMarker | null = null
const nearNote = ref('')
const locating = ref(false)

function km(a: [number, number], b: [number, number]) {
  const r = (d: number) => (d * Math.PI) / 180
  const h = Math.sin(r(b[0] - a[0]) / 2) ** 2 + Math.cos(r(a[0])) * Math.cos(r(b[0])) * Math.sin(r(b[1] - a[1]) / 2) ** 2
  return 12742 * Math.asin(Math.sqrt(h))
}

function locate() {
  error.value = ''
  nearNote.value = ''
  if (!navigator.geolocation) {
    error.value = 'Seu navegador não oferece localização. Use a busca no mapa.'
    return
  }
  locating.value = true
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      locating.value = false
      const at: [number, number] = [pos.coords.latitude, pos.coords.longitude]
      const sorted = places.value.map((p) => ({ p, d: km(at, [p.lat, p.lng]) })).sort((x, y) => x.d - y.d)
      const near = sorted.filter((x) => x.d <= 30)
      if (near.length) {
        map?.fitBounds(L.latLngBounds([at, ...near.slice(0, 8).map((x) => [x.p.lat, x.p.lng] as [number, number])]).pad(0.2), { maxZoom: 15 })
        nearNote.value = `${near.length} local(is) esportivo(s) a até 30 km de você.`
      } else {
        map?.setView(at, 11)
        nearNote.value = sorted.length
          ? `Nenhum local cadastrado a menos de 30 km. O mais próximo (${sorted[0]!.p.name}) fica a ${Math.round(sorted[0]!.d)} km. Que tal sugerir um local?`
          : 'Ainda não há locais cadastrados. Que tal sugerir um?'
      }
      me?.remove()
      me = L.circleMarker(at, { radius: 9, color: '#fff', weight: 3, fillColor: '#2563eb', fillOpacity: 1 })
        .bindTooltip('Você está aqui')
        .addTo(map!)
    },
    (err) => {
      locating.value = false
      error.value =
        err.code === err.PERMISSION_DENIED
          ? 'A localização está bloqueada. Libere o acesso à localização para este site nas configurações do navegador (cadeado ao lado do endereço) e tente de novo.'
          : err.code === err.TIMEOUT
            ? 'Demorou demais para obter sua localização. Tente de novo (ative o GPS/Wi-Fi do aparelho).'
            : 'Não foi possível obter sua localização agora.'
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
    formError.value = 'Clique no mapa para marcar o local.'
    return
  }
  busy.value = true
  try {
    await api.suggestPlace({
      name: form.name, address: form.address, city: form.city, uf: form.uf,
      description: form.description || undefined, sport_ids: form.sport_ids, lat: form.lat, lng: form.lng,
    })
    sent.value = 'Sugestão enviada! Depois de analisada pela equipe, o local aparece no mapa.'
    suggesting.value = false
    Object.assign(form, { name: '', address: '', city: '', uf: '', description: '', sport_ids: [], lat: null, lng: null })
    picker?.remove()
    picker = null
  } catch (e) {
    formError.value = e instanceof Error ? e.message : 'Não foi possível enviar'
  } finally {
    busy.value = false
  }
}

onMounted(async () => {
  map = L.map(mapEl.value!).setView([-23.55, -46.65], 6)
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
  }).addTo(map)
  layer = L.layerGroup().addTo(map)
  map.on('click', (e: L.LeafletMouseEvent) => {
    if (!suggesting.value) return
    form.lat = Number(e.latlng.lat.toFixed(6))
    form.lng = Number(e.latlng.lng.toFixed(6))
    picker?.remove()
    picker = L.circleMarker(e.latlng, { ...dot, fillColor: '#FFC107', color: '#0f172a' }).addTo(map!)
  })
  sports.value = await api.listSports().catch(() => [])
  await load()
})
onBeforeUnmount(() => map?.remove())
watch(sportId, load)
</script>

<template>
  <section>
    <div class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 class="text-2xl font-extrabold text-heading">Pratique</h1>
        <p class="text-sm text-ink-soft">Encontre quadras, parques e pistas para praticar seu esporte.</p>
      </div>
      <div class="flex flex-wrap gap-2">
        <select v-model="sportId" class="input" aria-label="Filtrar por esporte">
          <option value="">Todos os esportes</option>
          <option v-for="s in sports" :key="s.id" :value="s.id">{{ s.name }}</option>
        </select>
        <button type="button" class="btn-secondary" title="Mostra os locais mais próximos da sua posição" :disabled="locating" @click="locate">{{ locating ? 'Localizando…' : '📍 Perto de mim' }}</button>
        <button type="button" class="btn-primary" title="Indique no mapa uma quadra, parque ou pista que ainda não está aqui" @click="startSuggest">{{ suggesting ? 'Cancelar' : 'Sugerir um local' }}</button>
      </div>
    </div>

    <ErrorMessage v-if="error" :message="error" class="mt-4" />
    <p v-if="nearNote" role="status" class="mt-4 rounded-xl bg-brand-soft px-4 py-3 text-sm font-medium text-heading">{{ nearNote }}</p>
    <p v-if="sent" role="status" class="mt-4 rounded-xl bg-brand-soft px-4 py-3 text-sm font-medium text-heading">{{ sent }}</p>

    <div ref="mapEl" class="relative z-0 mt-4 h-[60vh] min-h-[22rem] w-full overflow-hidden rounded-2xl border border-line" role="application" aria-label="Mapa de locais esportivos" />

    <form v-if="suggesting" class="card mt-4 space-y-4 p-5" @submit.prevent="submit">
      <h2 class="text-lg font-bold">Sugerir um local</h2>
      <p class="text-sm text-ink-soft">
        1) Clique no mapa para marcar o ponto exato
        <span v-if="form.lat !== null" class="font-semibold text-heading">(marcado: {{ form.lat }}, {{ form.lng }})</span>.
        2) Preencha os dados abaixo.
      </p>
      <ErrorMessage v-if="formError" :message="formError" />
      <div class="grid gap-3 sm:grid-cols-2">
        <div><label class="label" for="pl-name">Nome do local</label><input id="pl-name" v-model="form.name" class="input" minlength="2" maxlength="80" required /></div>
        <div><label class="label" for="pl-addr">Endereço</label><input id="pl-addr" v-model="form.address" class="input" minlength="3" maxlength="200" required /></div>
        <div><label class="label" for="pl-city">Cidade</label><input id="pl-city" v-model="form.city" class="input" minlength="2" maxlength="80" required /></div>
        <div><label class="label" for="pl-uf">UF</label><input id="pl-uf" v-model="form.uf" class="input sm:max-w-24" minlength="2" maxlength="2" required /></div>
      </div>
      <fieldset>
        <legend class="label">Esportes praticados</legend>
        <div class="flex flex-wrap gap-3">
          <label v-for="s in sports" :key="s.id" class="flex items-center gap-1 text-sm">
            <input v-model="form.sport_ids" type="checkbox" :value="s.id" class="accent-brand-500" /> {{ s.name }}
          </label>
        </div>
      </fieldset>
      <div><label class="label" for="pl-desc">Descrição (opcional)</label><textarea id="pl-desc" v-model="form.description" class="input" rows="2" maxlength="500" /></div>
      <button class="btn-primary" :disabled="busy || form.sport_ids.length === 0">{{ busy ? 'Enviando…' : 'Enviar sugestão' }}</button>
    </form>

    <ul class="mt-6 grid gap-3 sm:grid-cols-2">
      <li v-for="p in places" :key="p.id" class="card p-4">
        <p class="font-bold text-heading">{{ p.name }}</p>
        <p class="text-sm text-ink-soft">{{ p.address }} · {{ p.city }}/{{ p.uf }}</p>
        <p class="mt-1 flex flex-wrap gap-1 text-xs">
          <span v-for="s in p.sports" :key="s.id" class="rounded-full bg-accent-400 px-2 py-0.5 font-bold text-slate-900">{{ s.name }}</span>
        </p>
        <p v-if="p.description" class="mt-2 text-sm">{{ p.description }}</p>
        <a
          :href="`https://www.openstreetmap.org/directions?to=${p.lat}%2C${p.lng}`"
          target="_blank" rel="noopener noreferrer" class="mt-2 inline-block text-sm font-semibold text-heading underline"
        >Como chegar</a>
      </li>
    </ul>
    <p v-if="places.length === 0 && !error" class="mt-6 text-center text-ink-mute">
      Nenhum local cadastrado para este filtro ainda.
      <RouterLink :to="{ name: 'home' }" class="underline">Ver eventos</RouterLink>
    </p>
  </section>
</template>
