<script setup lang="ts">
import { computed } from 'vue'

// Paginação por deslocamento (offset): "Anterior / Próxima" com a posição atual.
const props = defineProps<{ total: number; limit: number; offset: number }>()
const emit = defineEmits<{ go: [offset: number] }>()

const page = computed(() => Math.floor(props.offset / props.limit) + 1)
const pages = computed(() => Math.max(1, Math.ceil(props.total / props.limit)))
</script>

<template>
  <nav v-if="pages > 1" class="mt-4 flex items-center justify-between gap-3 text-sm" aria-label="Paginação">
    <button class="btn-secondary" :disabled="page <= 1" @click="emit('go', Math.max(0, offset - limit))">← Anterior</button>
    <span class="text-ink-soft">Página {{ page }} de {{ pages }} · {{ total }} no total</span>
    <button class="btn-secondary" :disabled="page >= pages" @click="emit('go', offset + limit)">Próxima →</button>
  </nav>
</template>
