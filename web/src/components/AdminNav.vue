<script setup lang="ts">
import { RouterLink } from 'vue-router'

// Abas do painel (mesmas seções do original: usuários, eventos, esportes).
const tabs = [
  { to: 'admin', label: 'Início' },
  { to: 'admin-users', label: 'Usuários' },
  { to: 'admin-events', label: 'Eventos' },
  { to: 'admin-payouts', label: 'Repasses' },
  { to: 'admin-reports', label: 'Denúncias' },
  { to: 'admin-places', label: 'Locais' },
  { to: 'admin-sports', label: 'Esportes' },
  { to: 'admin-audit', label: 'Auditoria' },
] as const
</script>

<template>
  <nav class="mb-6 flex gap-2 overflow-x-auto border-b border-line pb-3 [mask-image:linear-gradient(to_right,black_92%,transparent)] sm:[mask-image:none]" aria-label="Administração">
    <RouterLink
      v-for="tab in tabs"
      :key="tab.to"
      :to="{ name: tab.to }"
      class="shrink-0 rounded-full px-4 py-2 text-sm font-semibold text-ink-soft transition hover:bg-brand-soft"
      :active-class="tab.to === 'admin' ? '' : '!bg-brand-500 !text-white'"
      exact-active-class="!bg-brand-500 !text-white"
    >
      {{ tab.label }}
    </RouterLink>
  </nav>
</template>
