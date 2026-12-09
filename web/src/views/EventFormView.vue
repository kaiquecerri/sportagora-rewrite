<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api, type Sport } from '@/api'
import ErrorMessage from '@/components/ErrorMessage.vue'
import { localInputToIso } from '@/lib/format'
import { validateImageFile } from '@/lib/media'

const router = useRouter()
const sports = ref<Sport[]>([])
const error = ref('')
const loading = ref(false)

const bannerFile = ref<File | null>(null)
const bannerPreview = ref('')

function onBanner(e: Event) {
  const file = (e.target as HTMLInputElement).files?.[0] ?? null
  error.value = ''
  if (bannerPreview.value) URL.revokeObjectURL(bannerPreview.value)
  bannerPreview.value = ''
  bannerFile.value = null
  if (!file) return
  const problem = validateImageFile(file)
  if (problem) {
    error.value = problem
    return
  }
  bannerFile.value = file
  bannerPreview.value = URL.createObjectURL(file)
}

const form = reactive({
  title: '',
  description: '',
  sportId: '',
  startsAt: '',
  endsAt: '',
  uf: '',
  city: '',
  street: '',
  houseNumber: '',
  district: '',
  cep: '',
})

async function submit() {
  loading.value = true
  error.value = ''
  try {
    const created = await api.createEvent({
      sport_id: Number(form.sportId),
      title: form.title,
      description: form.description,
      starts_at: localInputToIso(form.startsAt),
      ends_at: localInputToIso(form.endsAt),
      address: {
        uf: form.uf,
        city: form.city,
        // campos opcionais vazios não são enviados (a API recusa string vazia no CEP)
        ...(form.street && { street: form.street }),
        ...(form.houseNumber && { house_number: form.houseNumber }),
        ...(form.district && { district: form.district }),
        ...(form.cep && { cep: form.cep.replace(/\D/g, '') }),
      },
    })
    if (bannerFile.value) {
      // O evento já existe; se só a imagem falhar, dá para enviá-la de novo na página do evento.
      await api.uploadEventBanner(created.id, bannerFile.value).catch(() => undefined)
    }
    await router.push({ name: 'event', params: { id: created.id } })
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Não foi possível criar o evento'
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  try {
    sports.value = await api.listSports()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Erro ao carregar os esportes'
  }
})
</script>

<template>
  <section class="mx-auto max-w-2xl">
    <h1 class="text-2xl font-extrabold text-brand-700">Criar evento</h1>
    <form class="card mt-6 space-y-4 p-6" @submit.prevent="submit">
      <ErrorMessage v-if="error" :message="error" />

      <div>
        <label class="label" for="title">Título</label>
        <input id="title" v-model="form.title" class="input" minlength="3" maxlength="100" required />
      </div>
      <div>
        <label class="label" for="description">Descrição</label>
        <textarea id="description" v-model="form.description" class="input" rows="4" maxlength="5000" required />
      </div>
      <div>
        <label class="label" for="banner">Imagem de capa (opcional)</label>
        <input id="banner" type="file" accept="image/jpeg,image/png,image/webp" class="input" @change="onBanner" />
        <img v-if="bannerPreview" :src="bannerPreview" alt="Prévia da capa" class="mt-2 aspect-video w-56 rounded-xl object-cover" />
      </div>
      <div>
        <label class="label" for="sport">Esporte</label>
        <select id="sport" v-model="form.sportId" class="input" required>
          <option value="" disabled>Selecione</option>
          <option v-for="sport in sports" :key="sport.id" :value="sport.id">{{ sport.name }}</option>
        </select>
      </div>

      <div class="grid gap-4 sm:grid-cols-2">
        <div>
          <label class="label" for="starts">Início</label>
          <input id="starts" v-model="form.startsAt" class="input" type="datetime-local" required />
        </div>
        <div>
          <label class="label" for="ends">Fim</label>
          <input id="ends" v-model="form.endsAt" class="input" type="datetime-local" required />
        </div>
      </div>

      <fieldset class="grid gap-4 sm:grid-cols-6">
        <legend class="label">Local</legend>
        <div class="sm:col-span-2">
          <label class="label" for="city">Cidade</label>
          <input id="city" v-model="form.city" class="input" maxlength="60" required />
        </div>
        <div>
          <label class="label" for="uf">UF</label>
          <input id="uf" v-model="form.uf" class="input uppercase" minlength="2" maxlength="2" required />
        </div>
        <div class="sm:col-span-3">
          <label class="label" for="street">Rua (opcional)</label>
          <input id="street" v-model="form.street" class="input" maxlength="100" />
        </div>
        <div>
          <label class="label" for="number">Número</label>
          <input id="number" v-model="form.houseNumber" class="input" maxlength="6" />
        </div>
        <div class="sm:col-span-3">
          <label class="label" for="district">Bairro</label>
          <input id="district" v-model="form.district" class="input" maxlength="100" />
        </div>
        <div class="sm:col-span-2">
          <label class="label" for="cep">CEP</label>
          <input id="cep" v-model="form.cep" class="input" inputmode="numeric" maxlength="9" placeholder="06400-000" />
        </div>
      </fieldset>

      <button class="btn-primary" :disabled="loading">{{ loading ? 'Criando…' : 'Criar evento' }}</button>
    </form>
  </section>
</template>
