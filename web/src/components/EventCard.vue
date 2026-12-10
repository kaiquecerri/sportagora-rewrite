<script setup lang="ts">
import { RouterLink } from 'vue-router'
import type { EventItem } from '@/api'
import { formatDateTime } from '@/lib/format'
import EventBanner from '@/components/EventBanner.vue'

defineProps<{ event: EventItem; manage?: boolean }>()
</script>

<template>
  <RouterLink
    :to="{ name: 'event', params: { id: event.id } }"
    class="card group flex flex-col overflow-hidden transition duration-300 hover:-translate-y-1 hover:shadow-xl"
  >
    <div class="relative">
      <EventBanner :event="event" class="aspect-video" />
      <span class="absolute left-3 top-3 rounded-full bg-accent-400 px-3 py-1 text-xs font-bold text-slate-900 shadow">
        {{ event.sport.name }}
      </span>
    </div>
    <div class="flex flex-1 flex-col p-4">
      <h3 class="text-lg font-bold leading-snug text-heading">{{ event.title }}</h3>
      <p class="mt-1 text-sm font-medium first-letter:uppercase text-ink-soft">{{ formatDateTime(event.starts_at) }}</p>
      <p class="mt-1 text-sm text-ink-mute">{{ event.address.city }} · {{ event.address.uf }}</p>
      <span class="mt-4 w-full" :class="manage ? 'btn-secondary' : 'btn-primary'">{{ manage ? 'Gerenciar evento' : 'Ver evento' }}</span>
    </div>
  </RouterLink>
</template>
