<script setup lang="ts">
import { tt } from '@/lib/i18n'
import { onMounted, ref } from 'vue'
import { api, type Sport, type SportSuggestion } from '@/api'
import AdminNav from '@/components/AdminNav.vue'
import ErrorMessage from '@/components/ErrorMessage.vue'
import ImageUpload from '@/components/ImageUpload.vue'
import { confirmDialog } from '@/lib/confirm'
import { sportIconSrc } from '@/lib/media'

const sports = ref<Sport[]>([])
const suggestions = ref<SportSuggestion[]>([])
const loading = ref(true)
const error = ref('')
const newName = ref('')
const editingId = ref<number | null>(null)
const editName = ref('')
const openImageId = ref<number | null>(null)

async function load() {
  try {
    sports.value = await api.listSports()
    suggestions.value = (await api.adminSportSuggestions(50, 0).catch(() => null))?.items ?? []
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Erro ao carregar esportes')
  } finally {
    loading.value = false
  }
}

async function run(action: () => Promise<unknown>, fallback: string) {
  error.value = ''
  try {
    await action()
    await load()
  } catch (e) {
    error.value = e instanceof Error ? e.message : fallback
  }
}

const create = () =>
  run(async () => {
    await api.createSport(newName.value)
    newName.value = ''
  }, tt('Não foi possível criar o esporte'))

const decide = (s: SportSuggestion, action: 'approve' | 'reject') =>
  run(() => api.adminDecideSportSuggestion(s.id, action), tt('Não foi possível concluir'))

function startRename(s: Sport) {
  editingId.value = s.id
  editName.value = s.name
}

const saveRename = (s: Sport) =>
  run(async () => {
    await api.renameSport(s.id, editName.value)
    editingId.value = null
  }, tt('Não foi possível renomear'))

async function remove(s: Sport) {
  const ok = await confirmDialog({
    title: tt('Excluir esporte'),
    message: tt('Excluir "{name}"? Só é possível se nenhum evento usar esse esporte.', { name: s.name }),
    confirmText: tt('Excluir'),
    danger: true,
  })
  if (ok) await run(() => api.deleteSport(s.id), tt('Não foi possível excluir'))
}

onMounted(load)
</script>

<template>
  <section>
    <h1 class="text-2xl font-extrabold text-heading">{{ tt('Esportes') }}</h1>
    <AdminNav class="mt-4" />

    <div v-if="suggestions.length" class="card mb-4 p-4">
      <h2 class="font-bold text-heading">{{ tt('Sugestões de esporte ({n})', { n: suggestions.length }) }}</h2>
      <ul class="mt-2 space-y-2">
        <li v-for="s in suggestions" :key="s.id" class="flex flex-wrap items-center justify-between gap-2 text-sm">
          <span><strong>{{ s.name }}</strong> {{ tt('· sugerido por {name}', { name: s.user_name }) }}</span>
          <span class="flex gap-2">
            <button type="button" class="btn-primary !px-3 !py-1 text-xs" @click="decide(s, 'approve')">{{ tt('Aprovar') }}</button>
            <button type="button" class="btn-secondary !px-3 !py-1 text-xs" @click="decide(s, 'reject')">{{ tt('Recusar') }}</button>
          </span>
        </li>
      </ul>
    </div>

    <form class="card flex flex-wrap gap-3 p-4" @submit.prevent="create">
      <input v-model="newName" class="input min-w-0 flex-1" :placeholder="tt('Nome do novo esporte')" :aria-label="tt('Nome do novo esporte')" minlength="2" maxlength="30" required />
      <button class="btn-primary">{{ tt('+ Adicionar') }}</button>
    </form>

    <ErrorMessage v-if="error" :message="error" class="mt-4" />
    <div v-if="loading" class="mt-6 space-y-3" aria-busy="true">
      <div v-for="n in 4" :key="n" class="h-16 animate-pulse rounded-2xl bg-sunken" />
    </div>
    <ul v-else class="mt-4 space-y-3">
      <li v-for="s in sports" :key="s.id" class="card p-4">
        <div class="flex flex-wrap items-center gap-3">
          <img v-if="sportIconSrc(s)" :src="sportIconSrc(s)!" alt="" class="h-12 w-12 rounded-full object-cover" />
          <div class="min-w-0 flex-1">
            <form v-if="editingId === s.id" class="flex gap-2" @submit.prevent="saveRename(s)">
              <input v-model="editName" class="input" minlength="2" maxlength="30" required :aria-label="tt('Novo nome')" />
              <button class="btn-primary">{{ tt('Salvar') }}</button>
              <button type="button" class="btn-secondary" @click="editingId = null">{{ tt('Cancelar') }}</button>
            </form>
            <p v-else class="truncate font-bold text-heading">{{ s.name }}</p>
          </div>
          <div v-if="editingId !== s.id" class="flex flex-wrap gap-2">
            <button class="btn-secondary" @click="startRename(s)">{{ tt('Renomear') }}</button>
            <button class="btn-secondary" @click="openImageId = openImageId === s.id ? null : s.id">{{ tt('Imagem') }}</button>
            <button class="btn-danger" @click="remove(s)">{{ tt('Excluir') }}</button>
          </div>
        </div>
        <div v-if="openImageId === s.id" class="mt-4 border-t border-line pt-4">
          <ImageUpload
            :label="tt('Ícone do esporte')"
            :src="sportIconSrc(s)"
            :removable="!!s.icon"
            round
            :aspect="1"
            :output-width="256"
            preview-class="h-20 w-20"
            :upload="async (f) => { await api.uploadSportImage(s.id, 'icon', f); await load() }"
            :remove="async () => { await api.removeSportImage(s.id, 'icon'); await load() }"
          />
        </div>
      </li>
    </ul>
  </section>
</template>
