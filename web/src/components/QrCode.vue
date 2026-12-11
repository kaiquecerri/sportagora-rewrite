<script setup lang="ts">
import { tt } from '@/lib/i18n'
import QRCode from 'qrcode'
import { ref, watch } from 'vue'

// Desenha o QR code do ingresso (sempre preto no branco, para qualquer leitor funcionar nos dois temas).
const props = defineProps<{ value: string; size?: number }>()
const src = ref('')

watch(
  () => props.value,
  async (value) => {
    src.value = await QRCode.toDataURL(value, { width: props.size ?? 240, margin: 2, errorCorrectionLevel: 'M' })
  },
  { immediate: true },
)
</script>

<template>
  <img v-if="src" :src="src" :width="size ?? 240" :height="size ?? 240" :alt="tt('QR code do ingresso')" class="rounded-xl bg-white" />
</template>
