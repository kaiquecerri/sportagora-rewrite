<script setup lang="ts">
import { RouterLink } from 'vue-router'
import type { EventItem } from '@/api'
import { formatDateTime } from '@/lib/format'
import { sportIconSrc } from '@/lib/media'

defineProps<{ event: EventItem }>()
</script>

<template>
  <RouterLink
    :to="{ name: 'event', params: { id: event.id } }"
    class="card group flex flex-col overflow-hidden transition duration-300 hover:-translate-y-1 hover:shadow-xl"
  >
    <div class="relative aspect-video bg-gradient-to-br from-brand-700 to-brand-400">
      <img
        v-if="event.banner"
        :src="event.banner"
        :alt="event.title"
        loading="lazy"
        class="h-full w-full object-cover"
      />
      <img
        v-else-if="sportIconSrc(event.sport)"
        :src="sportIconSrc(event.sport)!"
        alt=""
        class="absolute left-1/2 top-1/2 h-3/5 w-auto -translate-x-1/2 -translate-y-1/2 rounded-full border-4 border-white/70 shadow-lg"
      />
      <span class="absolute left-3 top-3 rounded-full bg-accent-400 px-3 py-1 text-xs font-bold text-slate-900 shadow">
        {{ event.sport.name }}
      </span>
    </div>
    <div class="flex flex-1 flex-col p-4">
      <h3 class="text-lg font-bold leading-snug text-brand-700">{{ event.title }}</h3>
      <p class="mt-1 text-sm font-medium first-letter:uppercase text-slate-700">{{ formatDateTime(event.starts_at) }}</p>
      <p class="mt-1 text-sm text-slate-500">{{ event.address.city }} · {{ event.address.uf }}</p>
      <span class="btn-primary mt-4 w-full">Participar</span>
    </div>
  </RouterLink>
</template>
