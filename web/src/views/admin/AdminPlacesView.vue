<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api, type Place } from '@/api'
import AdminNav from '@/components/AdminNav.vue'
import ErrorMessage from '@/components/ErrorMessage.vue'
import { confirmDialog } from '@/lib/confirm'

const places = ref<Place[]>([])
const status = ref<'pendente' | 'aprovado' | 'recusado'>('pendente')
const loading = ref(true)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    places.value = await api.adminPlaces(status.value)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Erro ao carregar locais'
  } finally {
    loading.value = false
  }
}

async function act(place: Place, action: 'approve' | 'reject' | 'delete') {
  if (action === 'delete') {
    const ok = await confirmDialog({
      title: 'Excluir local',
      message: `Excluir "${place.name}" definitivamente?`,
      confirmText: 'Excluir',
      danger: true,
    })
    if (!ok) return
  }
  try {
    await api.adminPlaceAction(place.id, action)
    await load()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Não foi possível concluir'
  }
}

onMounted(load)
</script>

<template>
  <section>
    <h1 class="text-2xl font-extrabold text-heading">Locais (Pratique)</h1>
    <AdminNav class="mt-4" />
    <div class="card flex items-center gap-3 p-4">
      <label class="label !mb-0" for="pl-status">Mostrar</label>
      <select id="pl-status" v-model="status" class="input sm:max-w-56" @change="load">
        <option value="pendente">Sugestões pendentes</option>
        <option value="aprovado">Aprovados</option>
        <option value="recusado">Recusados</option>
      </select>
    </div>
    <ErrorMessage v-if="error" :message="error" class="mt-4" />
    <div v-if="loading" class="mt-6 space-y-3" aria-busy="true">
      <div v-for="n in 4" :key="n" class="h-16 animate-pulse rounded-2xl bg-sunken" />
    </div>
    <p v-else-if="places.length === 0" class="mt-6 rounded-2xl border-2 border-dashed border-line-strong p-10 text-center text-ink-mute">Nada por aqui.</p>
    <ul v-else class="mt-4 space-y-3">
      <li v-for="p in places" :key="p.id" class="card space-y-1 p-4">
        <p class="font-bold text-heading">{{ p.name }}</p>
        <p class="text-sm text-ink-soft">{{ p.address }} · {{ p.city }}/{{ p.uf }} · {{ p.lat }}, {{ p.lng }}</p>
        <p class="text-xs">{{ p.sports.map((s) => s.name).join(', ') }}<span v-if="p.submitted_by_name"> · sugerido por {{ p.submitted_by_name }}</span></p>
        <p v-if="p.description" class="rounded-xl bg-sunken px-3 py-2 text-sm">{{ p.description }}</p>
        <div class="flex flex-wrap gap-2 pt-2">
          <button v-if="p.status !== 'aprovado'" class="btn-primary" @click="act(p, 'approve')">Aprovar</button>
          <button v-if="p.status === 'pendente'" class="btn-secondary" @click="act(p, 'reject')">Recusar</button>
          <button class="btn-danger" @click="act(p, 'delete')">Excluir</button>
        </div>
      </li>
    </ul>
  </section>
</template>
