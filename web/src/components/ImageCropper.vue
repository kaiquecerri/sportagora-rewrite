<script setup lang="ts">
import { tt } from '@/lib/i18n'
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

const props = defineProps<{
  file: File
  /** largura / altura do recorte (1 = quadrado, 4 = banner largo, 16/9 = capa) */
  aspect: number
  /** largura em pixels da imagem final */
  outputWidth: number
  round?: boolean
}>()
const emit = defineEmits<{ confirm: [file: File]; cancel: [] }>()

const frame = ref<HTMLDivElement | null>(null)
const img = new Image()
const src = URL.createObjectURL(props.file)
const loaded = ref(false)
const failed = ref(false)

// cabe em telas estreitas: 420px no máximo, senão a largura da tela menos as margens do diálogo
const fw = ref(Math.max(200, Math.min(420, window.innerWidth - 72)))
const fh = computed(() => fw.value / props.aspect)
const zoom = ref(1)
const ox = ref(0)
const oy = ref(0)

const baseScale = computed(() => (loaded.value ? Math.max(fw.value / img.naturalWidth, fh.value / img.naturalHeight) : 1))
const scale = computed(() => baseScale.value * zoom.value)
const dw = computed(() => (loaded.value ? img.naturalWidth * scale.value : 0))
const dh = computed(() => (loaded.value ? img.naturalHeight * scale.value : 0))

function clamp() {
  ox.value = Math.min(0, Math.max(fw.value - dw.value, ox.value))
  oy.value = Math.min(0, Math.max(fh.value - dh.value, oy.value))
}

function setZoom(value: number) {
  // mantém o centro do recorte parado enquanto aproxima/afasta
  const cx = (fw.value / 2 - ox.value) / scale.value
  const cy = (fh.value / 2 - oy.value) / scale.value
  zoom.value = value
  ox.value = fw.value / 2 - cx * scale.value
  oy.value = fh.value / 2 - cy * scale.value
  clamp()
}

let drag: { x: number; y: number; ox: number; oy: number } | null = null
function down(e: PointerEvent) {
  ;(e.currentTarget as HTMLElement).setPointerCapture(e.pointerId)
  drag = { x: e.clientX, y: e.clientY, ox: ox.value, oy: oy.value }
}
function move(e: PointerEvent) {
  if (!drag) return
  ox.value = drag.ox + e.clientX - drag.x
  oy.value = drag.oy + e.clientY - drag.y
  clamp()
}
function up() {
  drag = null
}
function key(e: KeyboardEvent) {
  const step = 10
  const d: Record<string, [number, number]> = {
    ArrowLeft: [step, 0],
    ArrowRight: [-step, 0],
    ArrowUp: [0, step],
    ArrowDown: [0, -step],
  }
  const delta = d[e.key]
  if (!delta) return
  e.preventDefault()
  ox.value += delta[0]
  oy.value += delta[1]
  clamp()
}
function wheel(e: WheelEvent) {
  setZoom(Math.min(4, Math.max(1, zoom.value - e.deltaY * 0.002)))
}

function confirm() {
  const ow = props.outputWidth
  const oh = Math.round(ow / props.aspect)
  const canvas = document.createElement('canvas')
  canvas.width = ow
  canvas.height = oh
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  ctx.imageSmoothingQuality = 'high'
  ctx.drawImage(img, -ox.value / scale.value, -oy.value / scale.value, fw.value / scale.value, fh.value / scale.value, 0, 0, ow, oh)
  canvas.toBlob(
    (blob) => {
      if (blob) emit('confirm', new File([blob], 'imagem.webp', { type: blob.type }))
    },
    'image/webp',
    0.92,
  )
}

onMounted(() => {
  if (frame.value) fw.value = Math.min(frame.value.parentElement?.clientWidth ?? 420, 480)
  img.onload = () => {
    loaded.value = true
    ox.value = (fw.value - dw.value) / 2
    oy.value = (fh.value - dh.value) / 2
  }
  img.onerror = () => (failed.value = true)
  img.src = src
})
onBeforeUnmount(() => URL.revokeObjectURL(src))
</script>

<template>
  <Teleport to="body">
    <div class="fixed inset-0 z-50 grid place-items-center bg-black/60 p-4" role="dialog" aria-modal="true" :aria-label="tt('Ajustar imagem')">
      <div class="max-h-[92dvh] w-full max-w-lg overflow-y-auto rounded-2xl bg-surface p-4 shadow-2xl sm:p-5">
        <h2 class="text-lg font-bold text-heading">{{ tt('Ajuste o enquadramento') }}</h2>
        <p class="mt-1 text-sm text-ink-soft">{{ tt('Arraste a imagem para posicionar e use o zoom para aproximar.') }}</p>

        <div class="mt-4 flex justify-center">
          <div
            ref="frame"
            tabindex="0"
            class="relative cursor-grab touch-none select-none overflow-hidden bg-sunken outline-none ring-2 ring-brand-500 focus-visible:ring-4 active:cursor-grabbing"
            :class="round ? 'rounded-full' : 'rounded-xl'"
            :style="{ width: fw + 'px', height: fh + 'px' }"
            @pointerdown="down"
            @pointermove="move"
            @pointerup="up"
            @pointercancel="up"
            @keydown="key"
            @wheel.prevent="wheel"
          >
            <img
              v-if="loaded"
              :src="src"
              :alt="tt('Imagem a recortar')"
              draggable="false"
              class="pointer-events-none absolute max-w-none"
              :style="{ width: dw + 'px', height: dh + 'px', left: ox + 'px', top: oy + 'px' }"
            />
            <p v-else-if="failed" class="p-4 text-sm text-danger">{{ tt('Não foi possível abrir esta imagem.') }}</p>
          </div>
        </div>

        <label class="label mt-4" for="zoom">{{ tt('Zoom') }}</label>
        <input
          id="zoom"
          type="range"
          min="1"
          max="4"
          step="0.01"
          :value="zoom"
          class="w-full accent-brand-500"
          @input="setZoom(Number(($event.target as HTMLInputElement).value))"
        />

        <div class="mt-5 flex justify-end gap-2">
          <button type="button" class="btn-secondary" @click="emit('cancel')">{{ tt('Cancelar') }}</button>
          <button type="button" class="btn-primary" :disabled="!loaded" @click="confirm">{{ tt('Usar esta imagem') }}</button>
        </div>
      </div>
    </div>
  </Teleport>
</template>
