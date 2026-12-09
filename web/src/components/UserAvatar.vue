<script setup lang="ts">
import { avatarSrc } from '@/lib/media'

// Moldura sempre quadrada e redonda: a imagem é cortada (object-cover) dentro dela,
// então a borda fica certinha qualquer que seja a foto.
defineProps<{ icon: string | null | undefined; alt?: string }>()
</script>

<template>
  <span class="inline-block aspect-square shrink-0 overflow-hidden rounded-full bg-slate-200">
    <img :src="avatarSrc(icon)" :alt="alt ?? ''" class="block h-full w-full object-cover" />
  </span>
</template>
