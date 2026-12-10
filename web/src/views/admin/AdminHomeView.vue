<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { api, type AdminStats } from '@/api'
import AdminNav from '@/components/AdminNav.vue'
import ErrorMessage from '@/components/ErrorMessage.vue'

const stats = ref<AdminStats | null>(null)
const error = ref('')

onMounted(async () => {
  try {
    stats.value = await api.adminStats()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Não foi possível carregar os números'
  }
})

const cards = [
  { key: 'users', label: 'Usuários', to: 'admin-users' },
  { key: 'organizers', label: 'Organizadores', to: 'admin-users' },
  { key: 'events_active', label: 'Eventos ativos', to: 'admin-events' },
  { key: 'events_upcoming', label: 'Eventos futuros', to: 'admin-events' },
  { key: 'registrations', label: 'Inscrições', to: 'admin-events' },
  { key: 'sports', label: 'Esportes', to: 'admin-sports' },
  { key: 'reports_open', label: 'Denúncias abertas', to: 'admin-reports' },
  { key: 'places_pending', label: 'Locais pendentes', to: 'admin-places' },
] as const
</script>

<template>
  <section>
    <h1 class="text-2xl font-extrabold text-heading">Administração</h1>
    <AdminNav class="mt-4" />
    <ErrorMessage v-if="error" :message="error" />
    <div v-else class="grid grid-cols-2 gap-4 sm:grid-cols-3">
      <RouterLink
        v-for="c in cards"
        :key="c.key"
        :to="{ name: c.to }"
        class="card block p-5 transition hover:-translate-y-0.5 hover:shadow-lg"
        :class="(c.key === 'reports_open' || c.key === 'places_pending') && stats && stats[c.key] > 0 && 'ring-2 ring-accent-400'"
      >
        <p class="text-sm font-medium text-ink-soft">{{ c.label }}</p>
        <p class="mt-1 text-3xl font-extrabold text-heading">{{ stats ? stats[c.key] : '…' }}</p>
      </RouterLink>
    </div>
  </section>
</template>
