<script setup lang="ts">
import { ref, watch } from 'vue'
import avatarPadrao from '@/assets/avatar-padrao.svg'
import { avatarSrc } from '@/lib/media'

// Moldura sempre quadrada e redonda: a imagem é cortada (object-cover) dentro dela,
// então a borda fica certinha qualquer que seja a foto.
const props = defineProps<{ icon: string | null | undefined; alt?: string }>()

// se o arquivo da foto sumir, cai no avatar padrão em vez de mostrar imagem quebrada
const failed = ref(false)
watch(() => props.icon, () => (failed.value = false))
</script>

<template>
  <span class="inline-block aspect-square shrink-0 overflow-hidden rounded-full bg-sunken">
    <img :src="failed ? avatarPadrao : avatarSrc(icon)" :alt="alt ?? ''" class="block h-full w-full object-cover" @error="failed = true" />
  </span>
</template>
