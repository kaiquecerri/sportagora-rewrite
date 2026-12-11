<script setup lang="ts">
import { t, tt } from '@/lib/i18n'
import { RouterLink } from 'vue-router'
import type { EventItem } from '@/api'
import { formatDateTime } from '@/lib/format'
import { formatMoney } from '@/lib/format'
import EventBanner from '@/components/EventBanner.vue'

defineProps<{ event: EventItem; manage?: boolean; level?: 'h2' | 'h3' }>()
</script>

<template>
  <RouterLink
    :to="{ name: 'event', params: { id: event.id } }"
    class="card group flex flex-col overflow-hidden transition duration-300 hover:-translate-y-1 hover:shadow-xl"
  >
    <div class="relative">
      <EventBanner :event="event" class="aspect-video" />
      <span class="absolute left-3 top-3 rounded-full bg-accent-400 px-3 py-1 text-xs font-bold text-slate-900 shadow">
        {{ tt(event.sport.name) }}
      </span>
    </div>
    <div class="flex flex-1 flex-col p-4">
      <component :is="level ?? 'h3'" class="text-lg font-bold leading-snug text-heading">{{ event.title }}</component>
      <p class="mt-1 text-sm font-medium first-letter:uppercase text-ink-soft">{{ formatDateTime(event.starts_at) }}</p>
      <p class="mt-1 text-sm text-ink-mute">{{ event.address.city }} · {{ event.address.uf }}</p>
      <div v-if="event.min_price != null" class="mt-3 flex items-center justify-between gap-2 text-sm">
        <span class="font-extrabold text-ink">
          <template v-if="Number(event.min_price) > 0"><span class="text-xs font-medium text-ink-mute">{{ t('card.from') }}</span>{{ formatMoney(event.min_price) }}</template>
          <template v-else>{{ t('card.free') }}</template>
        </span>
        <span
          class="rounded-full px-2 py-0.5 text-xs font-bold"
          :class="event.spots_left === 0 ? 'bg-sunken text-ink-mute' : (event.spots_left ?? 0) <= 5 ? 'bg-amber-100 text-amber-800 dark:bg-amber-900/50 dark:text-amber-200' : 'bg-sunken text-ink-soft'"
        >
          {{ event.spots_left === 0 ? tt('Esgotado') : event.spots_left === 1 ? tt('Última vaga') : `${event.spots_left} vagas` }}
        </span>
      </div>
      <span class="mt-4 w-full" :class="manage ? 'btn-secondary' : 'btn-primary'">{{ manage ? tt('Gerenciar evento') : tt('Ver evento') }}</span>
    </div>
  </RouterLink>
</template>
