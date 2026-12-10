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
  { key: 'users', label: 'Usuários' },
  { key: 'organizers', label: 'Organizadores' },
  { key: 'events_active', label: 'Eventos ativos' },
  { key: 'events_upcoming', label: 'Eventos futuros' },
  { key: 'registrations', label: 'Inscrições' },
  { key: 'sports', label: 'Esportes' },
  { key: 'reports_open', label: 'Denúncias abertas' },
  { key: 'places_pending', label: 'Locais pendentes' },
] as const
</script>

<template>
  <section>
    <h1 class="text-2xl font-extrabold text-heading">Administração</h1>
    <AdminNav class="mt-4" />
    <ErrorMessage v-if="error" :message="error" />
    <div v-else class="grid grid-cols-2 gap-4 sm:grid-cols-3">
      <div v-for="c in cards" :key="c.key" class="card p-5">
        <p class="text-sm font-medium text-ink-soft">{{ c.label }}</p>
        <p class="mt-1 text-3xl font-extrabold text-heading">{{ stats ? stats[c.key] : '…' }}</p>
      </div>
    </div>
    <div class="mt-6 grid gap-4 sm:grid-cols-3">
      <RouterLink :to="{ name: 'admin-users' }" class="btn-primary">Pesquisar usuários</RouterLink>
      <RouterLink :to="{ name: 'admin-events' }" class="btn-primary">Pesquisar eventos</RouterLink>
      <RouterLink :to="{ name: 'admin-sports' }" class="btn-primary">Gerenciar esportes</RouterLink>
      <RouterLink :to="{ name: 'admin-reports' }" class="btn-primary">Ver denúncias</RouterLink>
    </div>
  </section>
</template>
