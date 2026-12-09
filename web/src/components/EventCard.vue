<script setup lang="ts">
import { RouterLink } from 'vue-router'
import type { EventItem } from '@/api'
import { formatDateTime } from '@/lib/format'

defineProps<{ event: EventItem }>()
</script>

<template>
  <RouterLink
    :to="{ name: 'event', params: { id: event.id } }"
    class="card block p-5 transition hover:-translate-y-0.5 hover:shadow-md"
  >
    <span class="rounded-full bg-brand-100 px-2.5 py-0.5 text-xs font-semibold text-brand-700">
      {{ event.sport.name }}
    </span>
    <h3 class="mt-3 text-lg font-bold leading-snug">{{ event.title }}</h3>
    <p class="mt-1 text-sm first-letter:uppercase text-slate-600">{{ formatDateTime(event.starts_at) }}</p>
    <p class="mt-1 text-sm text-slate-500">{{ event.address.city }} · {{ event.address.uf }}</p>
  </RouterLink>
</template>
