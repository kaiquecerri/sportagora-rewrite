<script setup lang="ts">
import { tt } from '@/lib/i18n'
import Pager from '@/components/Pager.vue'
import { usePaged } from '@/lib/paged'
import { onMounted, ref } from 'vue'
import { api, type EventPhoto, type Place } from '@/api'
import AdminNav from '@/components/AdminNav.vue'
import ErrorMessage from '@/components/ErrorMessage.vue'
import { confirmDialog } from '@/lib/confirm'

const places = ref<Place[]>([])
const { visible: placesPage, offset: pageOffset, total: pageTotal, go: goPage } = usePaged(places, 10)
const status = ref<'pendente' | 'aprovado' | 'recusado'>('pendente')
const loading = ref(true)
const error = ref('')
const heldPhotos = ref<EventPhoto[]>([])
const heldTotal = ref(0)

async function loadHeld() {
  const page = await api.adminPlacePhotos(12, 0).catch(() => null)
  heldPhotos.value = page?.items ?? []
  heldTotal.value = page?.total ?? 0
}

async function moderatePhoto(p: EventPhoto, action: 'approve' | 'reject') {
  try {
    await api.adminModeratePlacePhoto(p.id, action)
    await loadHeld()
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Não foi possível concluir')
  }
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    places.value = await api.adminPlaces(status.value)
    await loadHeld()
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Erro ao carregar locais')
  } finally {
    loading.value = false
  }
}

async function act(place: Place, action: 'approve' | 'reject' | 'delete') {
  if (action === 'delete') {
    const ok = await confirmDialog({
      title: tt('Excluir local'),
      message: tt('Excluir "{name}" definitivamente?', { name: place.name }),
      confirmText: tt('Excluir'),
      danger: true,
    })
    if (!ok) return
  }
  try {
    await api.adminPlaceAction(place.id, action)
    await load()
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Não foi possível concluir')
  }
}

onMounted(load)
</script>

<template>
  <section>
    <h1 class="text-2xl font-extrabold text-heading">{{ tt('Locais (Pratique)') }}</h1>
    <AdminNav class="mt-4" />
    <div class="card flex items-center gap-3 p-4">
      <label class="label !mb-0" for="pl-status">{{ tt('Mostrar') }}</label>
      <select id="pl-status" v-model="status" class="input sm:max-w-56" @change="load">
        <option value="pendente">{{ tt('Sugestões pendentes') }}</option>
        <option value="aprovado">{{ tt('Aprovados') }}</option>
        <option value="recusado">{{ tt('Recusados') }}</option>
      </select>
    </div>
    <ErrorMessage v-if="error" :message="error" class="mt-4" />
    <div v-if="heldPhotos.length" class="card mt-4 p-4">
      <h2 class="font-bold text-heading">{{ tt('Fotos retidas pelo robô ({n})', { n: heldTotal }) }}</h2>
      <p class="text-xs text-ink-mute">{{ tt('Fotos de locais marcadas para revisão. Só aparecem para o público se você aprovar.') }}</p>
      <ul class="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
        <li v-for="p in heldPhotos" :key="p.id" class="space-y-1">
          <img :src="p.path" :alt="tt('Foto retida')" class="aspect-[4/3] w-full rounded-xl object-cover" loading="lazy" />
          <div class="flex gap-1">
            <button type="button" class="btn-primary !px-3 !py-1 text-xs" @click="moderatePhoto(p, 'approve')">{{ tt('Aprovar') }}</button>
            <button type="button" class="btn-danger !px-3 !py-1 text-xs" @click="moderatePhoto(p, 'reject')">{{ tt('Apagar') }}</button>
          </div>
        </li>
      </ul>
    </div>
    <div v-if="loading" class="mt-6 space-y-3" aria-busy="true">
      <div v-for="n in 4" :key="n" class="h-16 animate-pulse rounded-2xl bg-sunken" />
    </div>
    <p v-else-if="places.length === 0" class="mt-6 rounded-2xl border-2 border-dashed border-line-strong p-10 text-center text-ink-mute">{{ tt('Nada por aqui.') }}</p>
    <ul v-else class="mt-4 space-y-3">
      <li v-for="p in placesPage" :key="p.id" class="card space-y-1 p-4">
        <p class="font-bold text-heading">{{ p.name }}</p>
        <p class="text-sm text-ink-soft">{{ p.address }} · {{ p.city }}/{{ p.uf }} · {{ p.lat }}, {{ p.lng }}</p>
        <p class="text-xs">{{ p.sports.map((s) => tt(s.name)).join(', ') }}<span v-if="p.submitted_by_name"> {{ tt('· sugerido por {name}', { name: p.submitted_by_name }) }}</span></p>
        <p v-if="p.description" class="rounded-xl bg-sunken px-3 py-2 text-sm">{{ p.description }}</p>
        <div class="flex flex-wrap gap-2 pt-2">
          <button v-if="p.status !== 'aprovado'" class="btn-primary" @click="act(p, 'approve')">{{ tt('Aprovar') }}</button>
          <button v-if="p.status === 'pendente'" class="btn-secondary" @click="act(p, 'reject')">{{ tt('Recusar') }}</button>
          <button class="btn-danger" @click="act(p, 'delete')">{{ tt('Excluir') }}</button>
        </div>
      </li>
    </ul>
    <Pager :total="pageTotal" :limit="10" :offset="pageOffset" @go="goPage" />
  </section>
</template>
