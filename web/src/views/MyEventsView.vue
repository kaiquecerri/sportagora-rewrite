<script setup lang="ts">
import { tt } from '@/lib/i18n'
import Pager from '@/components/Pager.vue'
import { usePaged } from '@/lib/paged'
import { onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { api, type EventItem } from '@/api'
import ErrorMessage from '@/components/ErrorMessage.vue'
import EventCard from '@/components/EventCard.vue'

const events = ref<EventItem[]>([])
const { visible: eventsPage, offset: pageOffset, total: pageTotal, go: goPage } = usePaged(events, 9)
const loading = ref(true)
const error = ref('')

onMounted(async () => {
  try {
    events.value = await api.myEvents()
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Erro ao carregar seus eventos')
  } finally {
    loading.value = false
  }
})

const isOver = (event: EventItem) => new Date(event.ends_at).getTime() <= Date.now()
</script>

<template>
  <section>
    <div class="flex flex-wrap items-center justify-between gap-3">
      <h1 class="text-2xl font-extrabold text-heading">{{ tt('Meus eventos') }}</h1>
      <RouterLink :to="{ name: 'event-new' }" class="btn-primary">{{ tt('Criar evento') }}</RouterLink>
    </div>

    <ErrorMessage v-if="error" :message="error" class="mt-4" />
    <p v-else-if="loading" class="mt-6 text-ink-mute">{{ tt('Carregando…') }}</p>
    <p
      v-else-if="events.length === 0"
      class="mt-6 rounded-2xl border-2 border-dashed border-line-strong p-10 text-center text-ink-mute"
    >
      <span class="block text-lg font-bold text-ink-soft">{{ tt('Nenhum evento por aqui ainda') }}</span>
      <span class="mt-1 block">{{ tt('Publique sua primeira partida, corrida ou treino em poucos minutos.') }}</span>
      <RouterLink :to="{ name: 'event-new' }" class="btn-primary mt-4">{{ tt('Criar o primeiro evento') }}</RouterLink>
    </p>
    <div v-else class="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
      <div v-for="event in eventsPage" :key="event.id" class="relative">
        <EventCard :event="event" manage level="h2" :class="{ 'opacity-60': isOver(event) }" />
        <span
          v-if="isOver(event)"
          class="absolute right-3 top-3 rounded-full bg-black/70 px-3 py-1 text-xs font-bold text-white"
        >
          {{ tt('Encerrado') }}
        </span>
        <RouterLink
          v-else
          :to="{ name: 'event-edit', params: { id: event.id } }"
          class="absolute right-3 top-3 rounded-full bg-surface px-3 py-1 text-xs font-bold text-heading shadow hover:underline"
        >
          {{ tt('Editar') }}
        </RouterLink>
        <RouterLink :to="{ name: 'event-checkin', params: { id: event.id } }" class="btn-secondary mt-2 w-full">
          {{ tt('Portaria · validar ingressos') }}
        </RouterLink>
      </div>
    </div>
    <Pager :total="pageTotal" :limit="9" :offset="pageOffset" @go="goPage" />
  </section>
</template>
