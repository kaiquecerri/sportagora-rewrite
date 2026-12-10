<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import type { EventItem } from '@/api'
import { sportGradient, sportIconSrc } from '@/lib/media'

// Capa do evento. Sem imagem (ou se o arquivo não carregar), mostra uma capa padrão com a
// cor e a silhueta do esporte: nenhum evento fica com "imagem quebrada" ou em branco.
const props = defineProps<{ event: Pick<EventItem, 'banner' | 'title' | 'sport'>; big?: boolean }>()

const failed = ref(false)
watch(() => props.event.banner, () => (failed.value = false))

const showImage = computed(() => !!props.event.banner && !failed.value)
const icon = computed(() => sportIconSrc(props.event.sport))
const background = computed(() => sportGradient(props.event.sport.name))
</script>

<template>
  <div class="relative overflow-hidden" :style="{ background }">
    <img
      v-if="showImage"
      :src="event.banner!"
      :alt="event.title"
      :loading="big ? 'eager' : 'lazy'"
      :fetchpriority="big ? 'high' : 'auto'"
      class="h-full w-full object-cover"
      @error="failed = true"
    />
    <template v-else>
      <!-- círculos decorativos -->
      <span class="absolute -left-10 -top-10 h-40 w-40 rounded-full bg-white/10" />
      <span class="absolute -bottom-16 -right-8 h-52 w-52 rounded-full bg-black/10" />
      <span class="absolute bottom-6 left-8 h-10 w-10 rounded-full bg-white/10" />
      <img
        v-if="icon"
        :src="icon"
        alt=""
        class="absolute left-1/2 top-1/2 w-auto -translate-x-1/2 -translate-y-1/2 rounded-full border-4 border-white/70 shadow-lg"
        :class="big ? 'h-2/5' : 'h-3/5'"
      />
    </template>
  </div>
</template>
