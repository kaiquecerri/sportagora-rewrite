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
    events.value = await api.myFavorites()
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Erro ao carregar seus favoritos')
  } finally {
    loading.value = false
  }
})

const isOver = (event: EventItem) => new Date(event.ends_at).getTime() <= Date.now()

async function remove(event: EventItem) {
  try {
    await api.unfavoriteEvent(event.id)
    events.value = events.value.filter((e) => e.id !== event.id)
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Não foi possível remover o favorito')
  }
}
</script>

<template>
  <section>
    <h1 class="text-2xl font-extrabold text-heading">{{ tt('Favoritos') }}</h1>
    <ErrorMessage v-if="error" :message="error" class="mt-4" />
    <div v-else-if="loading" class="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-3" aria-busy="true">
      <div v-for="n in 3" :key="n" class="h-72 animate-pulse rounded-2xl bg-sunken" />
    </div>
    <p
      v-else-if="events.length === 0"
      class="mt-6 rounded-2xl border-2 border-dashed border-line-strong p-10 text-center text-ink-mute"
    >
      <span class="block text-lg font-bold text-ink-soft">{{ tt('Nenhum favorito ainda') }}</span>
      <span class="mt-1 block">{{ tt('Toque em "Favoritar" na página de um evento para guardá-lo aqui.') }}</span>
      <RouterLink :to="{ name: 'home' }" class="btn-primary mt-4">{{ tt('Explorar eventos') }}</RouterLink>
    </p>
    <div v-else class="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
      <div v-for="event in eventsPage" :key="event.id" class="relative">
        <EventCard :event="event" level="h2" :class="{ 'opacity-60': isOver(event) }" />
        <span v-if="isOver(event)" class="absolute right-3 top-3 rounded-full bg-black/70 px-3 py-1 text-xs font-bold text-white">
          {{ tt('Encerrado') }}
        </span>
        <button type="button" class="btn-secondary mt-2 w-full" @click="remove(event)">{{ tt('Remover dos favoritos') }}</button>
      </div>
    </div>
    <Pager :total="pageTotal" :limit="9" :offset="pageOffset" @go="goPage" />
  </section>
</template>
