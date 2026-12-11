<script setup lang="ts">
import { tt } from '@/lib/i18n'
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { onBeforeRouteLeave, RouterLink, useRouter } from 'vue-router'
import { api, type EventItem, type Sport } from '@/api'
import ErrorMessage from '@/components/ErrorMessage.vue'
import ImageCropper from '@/components/ImageCropper.vue'
import ImageUpload from '@/components/ImageUpload.vue'
import RichTextEditor from '@/components/RichTextEditor.vue'
import { confirmDialog } from '@/lib/confirm'
import { formatCep, lookupCep, onlyCepDigits } from '@/lib/cep'
import { isoToLocalInput, localInputToIso } from '@/lib/format'
import { validateImageFile } from '@/lib/media'

// Sem `id` = criar evento; com `id` = editar.
const props = defineProps<{ id?: number }>()
const editing = computed(() => props.id !== undefined)

const router = useRouter()
const sports = ref<Sport[]>([])
const suggestedSport = ref('')
const isOther = computed(() => sports.value.find((s) => String(s.id) === form.sportId)?.name === tt('Outro'))
const original = ref<EventItem | null>(null)
const error = ref('')
const loading = ref(false)
const loadingEvent = ref(false)

const form = reactive({
  title: '',
  description: '',
  sportId: '',
  startsAt: '',
  endsAt: '',
  cep: '',
  street: '',
  houseNumber: '',
  district: '',
  city: '',
  uf: '',
})

// ---------- capa (obrigatória) ----------
const pickedBanner = ref<File | null>(null)
const bannerFile = ref<File | null>(null)
const bannerPreview = ref('')

function onBanner(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0] ?? null
  input.value = ''
  error.value = ''
  if (!file) return
  const problem = validateImageFile(file)
  if (problem) {
    error.value = problem
    return
  }
  pickedBanner.value = file // abre o recorte
}

function onBannerCropped(file: File) {
  pickedBanner.value = null
  bannerFile.value = file
  if (bannerPreview.value) URL.revokeObjectURL(bannerPreview.value)
  bannerPreview.value = URL.createObjectURL(file)
}

onBeforeUnmount(() => bannerPreview.value && URL.revokeObjectURL(bannerPreview.value))

async function replaceBanner(file: File) {
  original.value = await api.uploadEventBanner(props.id!, file)
}

// ---------- alterações não salvas ----------
// Quem preencheu metade do formulário e clica em outro link perde o trabalho: avisamos antes.
const dirty = ref(false)
const tracking = ref(false)
watch([form, bannerFile], () => {
  if (tracking.value) dirty.value = true
})
onBeforeRouteLeave(async () => {
  if (!dirty.value) return true
  return confirmDialog({
    title: tt('Sair sem salvar?'),
    message: tt('Você preencheu dados do evento que ainda não foram salvos. Se sair agora, eles serão perdidos.'),
    confirmText: tt('Sair sem salvar'),
    cancelText: tt('Continuar editando'),
    danger: true,
  })
})

// ---------- CEP ----------
const cepStatus = ref<'idle' | 'loading' | 'ok' | 'notfound' | 'error'>('idle')

watch(
  () => form.cep,
  async (value) => {
    const digits = onlyCepDigits(value)
    if (value !== formatCep(value)) form.cep = formatCep(value)
    if (digits.length < 8) {
      cepStatus.value = 'idle'
      return
    }
    cepStatus.value = 'loading'
    try {
      const found = await lookupCep(digits)
      if (onlyCepDigits(form.cep) !== digits) return // o usuário já mudou o CEP
      if (!found) {
        cepStatus.value = 'notfound'
        return
      }
      // só preenche o que o CEP traz; ruas genéricas (CEP de cidade pequena) ficam para o usuário
      if (found.street) form.street = found.street
      if (found.district) form.district = found.district
      form.city = found.city
      form.uf = found.uf
      cepStatus.value = 'ok'
    } catch {
      cepStatus.value = 'error'
    }
  },
)

// ---------- carregar (edição) ----------
async function loadEvent() {
  loadingEvent.value = true
  try {
    const ev = await api.getEvent(props.id!)
    original.value = ev
    Object.assign(form, {
      title: ev.title,
      description: ev.description,
      sportId: String(ev.sport.id),
      startsAt: isoToLocalInput(ev.starts_at),
      endsAt: isoToLocalInput(ev.ends_at),
      cep: formatCep(ev.address.cep ?? ''),
      street: ev.address.street ?? '',
      houseNumber: ev.address.house_number ?? '',
      district: ev.address.district ?? '',
      city: ev.address.city ?? '',
      uf: ev.address.uf ?? '',
    })
    if (new Date(ev.starts_at) <= new Date()) error.value = tt('Este evento já começou e não pode mais ser editado.')
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Erro ao carregar o evento')
  } finally {
    loadingEvent.value = false
  }
}

onMounted(async () => {
  void (editing.value ? loadEvent() : Promise.resolve()).then(() => nextTick(() => (tracking.value = true)))
  try {
    // tt('Outro') fica sempre por último na lista
    sports.value = (await api.listSports()).sort((a, b) => Number(a.name === tt('Outro')) - Number(b.name === tt('Outro')) || a.name.localeCompare(b.name, 'pt-BR'))
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Erro ao carregar os esportes')
  }
})

// ---------- validação no navegador (mensagens claras antes de ir ao servidor) ----------
const startsChanged = computed(
  () => !editing.value || (original.value && localInputToIso(form.startsAt) !== new Date(original.value.starts_at).toISOString()),
)

function validate(): string {
  if (!form.description.replace(/<[^>]*>|&nbsp;|\s/g, '')) return tt('Escreva a descrição do evento.')
  if (!editing.value && !bannerFile.value) return tt('Escolha a imagem de capa do evento.')
  if (editing.value && !original.value?.banner && !bannerFile.value) return tt('Escolha a imagem de capa do evento.')
  const start = new Date(form.startsAt)
  const end = new Date(form.endsAt)
  if (startsChanged.value && start.getTime() <= Date.now()) return tt('O início do evento precisa ser em uma data e hora futuras.')
  if (end.getTime() <= start.getTime()) return tt('O fim do evento precisa ser depois do início.')
  if (onlyCepDigits(form.cep).length !== 8 && form.cep) return tt('CEP incompleto: informe os 8 números.')
  return ''
}

function address() {
  return {
    uf: form.uf,
    city: form.city,
    street: form.street,
    // opcionais vazios não são enviados (a API recusa string vazia no CEP)
    ...(form.houseNumber && { house_number: form.houseNumber }),
    ...(form.district && { district: form.district }),
    ...(onlyCepDigits(form.cep).length === 8 && { cep: onlyCepDigits(form.cep) }),
  }
}

async function submit() {
  error.value = validate()
  if (error.value) return
  loading.value = true
  try {
    if (editing.value) {
      const changes: Parameters<typeof api.updateEvent>[1] = {
        sport_id: Number(form.sportId),
        title: form.title,
        description: form.description,
        ends_at: localInputToIso(form.endsAt),
        address: address(),
      }
      if (startsChanged.value) changes.starts_at = localInputToIso(form.startsAt)
      await api.updateEvent(props.id!, changes)
      if (bannerFile.value) await api.uploadEventBanner(props.id!, bannerFile.value)
      dirty.value = false
      await router.push({ name: 'event', params: { id: props.id } })
      return
    }

    const created = await api.createEvent({
      sport_id: Number(form.sportId),
      title: form.title,
      description: form.description,
      starts_at: localInputToIso(form.startsAt),
      ends_at: localInputToIso(form.endsAt),
      address: address(),
    })
    try {
      await api.uploadEventBanner(created.id, bannerFile.value!)
    } catch (e) {
      // a capa é obrigatória: sem ela o evento não fica no ar
      await api.deleteEvent(created.id).catch(() => undefined)
      throw e
    }
    if (isOther.value && suggestedSport.value.trim()) await api.suggestSport(suggestedSport.value.trim()).catch(() => undefined)
    dirty.value = false
    await router.push({ name: 'event', params: { id: created.id } })
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Não foi possível salvar o evento')
  } finally {
    loading.value = false
  }
}

// Etapas: só avança quando os campos da etapa atual estão válidos.
const step = ref(1)
const formEl = ref<HTMLFormElement | null>(null)
function stepValid(n: number): boolean {
  const box = formEl.value?.querySelectorAll<HTMLElement>(`[data-step="${n}"]`)[0]
  const fields = box?.querySelectorAll<HTMLInputElement>('input, select, textarea') ?? []
  for (const f of fields) {
    if (!f.checkValidity()) {
      step.value = n
      void nextTick(() => f.reportValidity())
      return false
    }
  }
  return true
}
function nextStep() {
  if (stepValid(step.value)) step.value++
}
function goStep(n: number) {
  if (n <= step.value) step.value = n
  else for (let i = step.value; i < n; i++) if (!stepValid(i)) return
  step.value = n
}

const cepHint = computed(
  () =>
    ({
      idle: tt('Digite o CEP para preencher o endereço automaticamente.'),
      loading: tt('Buscando endereço…'),
      ok: tt('Endereço preenchido pelo CEP. Confira e ajuste se precisar.'),
      notfound: tt('CEP não encontrado. Preencha o endereço manualmente.'),
      error: tt('Não foi possível consultar o CEP agora. Preencha o endereço manualmente.'),
    })[cepStatus.value],
)
</script>

<template>
  <section class="mx-auto max-w-2xl">
    <h1 class="text-2xl font-extrabold text-heading">{{ editing ? tt('Editar evento') : tt('Criar evento') }}</h1>
    <div v-if="loadingEvent" class="mt-6 space-y-3" aria-busy="true">
      <div class="h-12 animate-pulse rounded-xl bg-sunken" /><div class="h-48 animate-pulse rounded-xl bg-sunken" />
    </div>

    <p v-if="!loadingEvent" class="mt-1 text-sm text-ink-mute">
      {{ tt('Campos com') }} <span class="font-bold text-brand-500">*</span> {{ tt('são obrigatórios.') }}
      <template v-if="!editing">{{ tt('Os ingressos você adiciona logo depois de criar o evento.') }}</template>
    </p>

    <form v-if="!loadingEvent" ref="formEl" class="card mt-4 space-y-4 p-4 sm:p-6" @submit.prevent="step < 3 ? nextStep() : submit()">
      <ol class="flex gap-1.5 text-xs font-bold sm:gap-2" :aria-label="tt('Etapas')">
        <li v-for="(t, i) in [tt('Sobre o evento'), tt('Quando'), tt('Onde')]" :key="t" class="flex-1">
          <button
            type="button"
            class="w-full rounded-full px-1.5 py-1.5 text-[11px] leading-tight transition sm:px-3 sm:text-xs"
            :class="step === i + 1 ? 'bg-brand-500 text-white' : step > i + 1 ? 'bg-brand-soft text-heading' : 'bg-sunken text-ink-mute'"
            :aria-current="step === i + 1 ? 'step' : undefined"
            @click="goStep(i + 1)"
          >{{ i + 1 }} · {{ t }}</button>
        </li>
      </ol>

      <ErrorMessage v-if="error" :message="error" />

      <div v-show="step === 1" data-step="1" class="space-y-4">
      <div>
        <label class="label" for="title">{{ tt('Título') }} <span class="text-brand-500">*</span></label>
        <input id="title" v-model="form.title" class="input" minlength="3" maxlength="100" required />
      </div>
      <div>
        <label class="label" for="description">{{ tt('Descrição') }}</label>
        <RichTextEditor id="description" v-model="form.description" :placeholder="tt('Conte os detalhes do evento…')" />
      </div>

      <div>
        <template v-if="editing && original?.banner">
          <ImageUpload
            :label="tt('Imagem de capa')"
            :src="original.banner"
            :removable="false"
            :aspect="16 / 9"
            :output-width="1280"
            preview-class="aspect-video w-48"
            :upload="replaceBanner"
          />
        </template>
        <template v-else>
          <label class="label" for="banner">{{ tt('Imagem de capa') }} <span class="text-brand-500">*</span> <span class="font-normal text-ink-mute">{{ tt('· formato 16:9, JPG/PNG/WebP') }}</span></label>
          <input
            id="banner"
            type="file"
            accept="image/jpeg,image/png,image/webp"
            class="input"
            :required="!bannerFile"
            @change="onBanner"
          />
          <img v-if="bannerPreview" :src="bannerPreview" :alt="tt('Prévia da capa')" class="mt-2 aspect-video w-56 rounded-xl object-cover" />
          <ImageCropper
            v-if="pickedBanner"
            :file="pickedBanner"
            :aspect="16 / 9"
            :output-width="1280"
            @confirm="onBannerCropped"
            @cancel="pickedBanner = null"
          />
        </template>
      </div>

      <div>
        <label class="label" for="sport">{{ tt('Esporte') }} <span class="text-brand-500">*</span></label>
        <select id="sport" v-model="form.sportId" class="input" required>
          <option value="" disabled>{{ tt('Selecione') }}</option>
          <option v-for="sport in sports" :key="sport.id" :value="String(sport.id)">{{ tt(sport.name) }}</option>
        </select>
        <div v-if="isOther" class="mt-2">
          <label class="label" for="sport-suggest">{{ tt('Qual esporte? (opcional)') }}</label>
          <input id="sport-suggest" v-model="suggestedSport" class="input" maxlength="30" :placeholder="tt('Ex.: Padel')" />
          <p class="mt-1 text-xs text-ink-mute">{{ tt('Seu evento fica em "Outro" e enviamos o nome para análise: se aprovado, o esporte entra na lista.') }}</p>
        </div>
      </div>

      </div>

      <div v-show="step === 2" data-step="2" class="space-y-4">
      <div class="grid gap-4 sm:grid-cols-2">
        <div>
          <label class="label" for="starts">{{ tt('Início') }} <span class="text-brand-500">*</span></label>
          <input id="starts" v-model="form.startsAt" class="input min-w-0 max-w-full" type="datetime-local" required />
        </div>
        <div>
          <label class="label" for="ends">{{ tt('Fim') }} <span class="text-brand-500">*</span></label>
          <input id="ends" v-model="form.endsAt" class="input min-w-0 max-w-full" type="datetime-local" :min="form.startsAt || undefined" required />
          <p v-if="form.startsAt && form.endsAt && form.endsAt <= form.startsAt" role="alert" class="mt-1 text-xs font-semibold text-danger">{{ tt('O fim precisa ser depois do início.') }}</p>
        </div>
      </div>

      </div>

      <fieldset v-show="step === 3" data-step="3" class="grid gap-4 sm:grid-cols-6">
        <legend class="sr-only">{{ tt('Local do evento') }}</legend>
        <div class="sm:col-span-6">
          <label class="label" for="cep">{{ tt('CEP') }}</label>
          <input id="cep" v-model="form.cep" class="input sm:max-w-48" inputmode="numeric" maxlength="9" placeholder="06400-000" />
          <p class="mt-1 text-xs text-ink-mute" role="status">{{ cepHint }}</p>
        </div>
        <div class="sm:col-span-4">
          <label class="label" for="street">{{ tt('Rua') }} <span class="text-brand-500">*</span></label>
          <input id="street" v-model="form.street" class="input" minlength="2" maxlength="100" required />
        </div>
        <div class="sm:col-span-2">
          <label class="label" for="number">{{ tt('Número') }}</label>
          <input id="number" v-model="form.houseNumber" class="input" maxlength="6" />
        </div>
        <div class="sm:col-span-6">
          <label class="label" for="district">{{ tt('Bairro') }}</label>
          <input id="district" v-model="form.district" class="input" maxlength="100" />
        </div>
        <div class="sm:col-span-4">
          <label class="label" for="city">{{ tt('Cidade') }} <span class="text-brand-500">*</span></label>
          <input id="city" v-model="form.city" class="input" minlength="2" maxlength="60" required />
        </div>
        <div class="sm:col-span-2">
          <label class="label" for="uf">{{ tt('UF') }} <span class="text-brand-500">*</span></label>
          <input id="uf" v-model="form.uf" class="input uppercase" minlength="2" maxlength="2" required />
        </div>
      </fieldset>

      <div class="flex flex-wrap gap-2 [&>*]:flex-1 sm:[&>*]:flex-none">
        <button v-if="step > 1" type="button" class="btn-secondary" @click="step--">{{ tt('← Voltar') }}</button>
        <button v-if="step < 3" type="button" class="btn-primary" @click="nextStep">{{ tt('Continuar →') }}</button>
        <button v-else class="btn-primary" :disabled="loading">
          {{ loading ? tt('Salvando…') : editing ? tt('Salvar alterações') : tt('Criar evento') }}
        </button>
        <RouterLink v-if="editing" :to="{ name: 'event', params: { id: props.id } }" class="btn-secondary">{{ tt('Cancelar') }}</RouterLink>
      </div>
    </form>
  </section>
</template>
