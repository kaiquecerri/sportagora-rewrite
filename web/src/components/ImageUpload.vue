<script setup lang="ts">
import { tt } from '@/lib/i18n'
import { ref } from 'vue'
import ErrorMessage from '@/components/ErrorMessage.vue'
import ImageCropper from '@/components/ImageCropper.vue'
import { ACCEPTED_TYPES, validateImageFile } from '@/lib/media'

const props = defineProps<{
  label: string
  /** URL da imagem atual (ou da imagem padrão, para exibir quando não há upload). */
  src: string | null
  /** Há uma imagem enviada que pode ser removida? */
  removable: boolean
  round?: boolean
  /** Proporção do recorte (largura/altura) e largura final: iguais às que o servidor usa. */
  aspect: number
  outputWidth: number
  /** Classes do formato da prévia, ex.: "h-28 w-28" ou "aspect-[4/1] w-full". */
  previewClass: string
  /** Faz o upload; deve lançar erro com mensagem legível se falhar. */
  upload: (file: File) => Promise<void>
  remove?: () => Promise<void>
}>()

const input = ref<HTMLInputElement | null>(null)
const picked = ref<File | null>(null)
const busy = ref(false)
const error = ref('')

async function run(action: () => Promise<void>, fallback: string) {
  busy.value = true
  error.value = ''
  try {
    await action()
  } catch (e) {
    error.value = e instanceof Error ? e.message : fallback
  } finally {
    busy.value = false
  }
}

function onPick(event: Event) {
  const el = event.target as HTMLInputElement
  const file = el.files?.[0]
  el.value = '' // permite escolher o mesmo arquivo de novo
  if (!file) return
  const problem = validateImageFile(file)
  if (problem) {
    error.value = problem
    return
  }
  error.value = ''
  picked.value = file // abre o recorte; o envio acontece ao confirmar
}

function onCropped(file: File) {
  picked.value = null
  void run(() => props.upload(file), tt('Não foi possível enviar a imagem'))
}
</script>

<template>
  <div>
    <p class="label">{{ label }}</p>
    <div class="flex flex-wrap items-center gap-4">
      <div
        class="overflow-hidden border-2 border-line bg-sunken"
        :class="[previewClass, round ? 'rounded-full' : 'rounded-xl']"
      >
        <img v-if="src" :src="src" :alt="label" class="h-full w-full object-cover" :class="{ 'opacity-50': busy }" />
      </div>
      <div class="flex flex-wrap gap-2">
        <input ref="input" type="file" class="hidden" :accept="ACCEPTED_TYPES.join(',')" @change="onPick" />
        <button type="button" class="btn-secondary" :disabled="busy" @click="input?.click()">
          {{ busy ? tt('Enviando…') : removable ? tt('Trocar imagem') : tt('Escolher imagem') }}
        </button>
        <button
          v-if="removable && remove"
          type="button"
          class="btn-danger"
          :disabled="busy"
          @click="run(remove!, tt('Não foi possível remover a imagem'))"
        >
          {{ tt('Remover') }}
        </button>
      </div>
    </div>
    <ErrorMessage v-if="error" :message="error" class="mt-2" />
    <ImageCropper
      v-if="picked"
      :file="picked"
      :aspect="aspect"
      :output-width="outputWidth"
      :round="round"
      @confirm="onCropped"
      @cancel="picked = null"
    />
  </div>
</template>
