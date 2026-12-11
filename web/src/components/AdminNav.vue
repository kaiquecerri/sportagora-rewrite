<script setup lang="ts">
import { tt } from '@/lib/i18n'
import { RouterLink } from 'vue-router'

// Abas do painel (mesmas seções do original: usuários, eventos, esportes).
const tabs = [
  { to: 'admin', label: tt('Início') },
  { to: 'admin-users', label: tt('Usuários') },
  { to: 'admin-events', label: tt('Eventos') },
  { to: 'admin-payouts', label: tt('Repasses') },
  { to: 'admin-reports', label: tt('Denúncias') },
  { to: 'admin-places', label: tt('Locais') },
  { to: 'admin-sports', label: tt('Esportes') },
  { to: 'admin-audit', label: tt('Auditoria') },
] as const
</script>

<template>
  <nav class="mb-6 flex gap-2 overflow-x-auto border-b border-line pb-3 [mask-image:linear-gradient(to_right,black_92%,transparent)] sm:[mask-image:none]" :aria-label="tt('Administração')">
    <RouterLink
      v-for="tab in tabs"
      :key="tab.to"
      :to="{ name: tab.to }"
      class="shrink-0 rounded-full px-4 py-2 text-sm font-semibold text-ink-soft transition hover:bg-brand-soft"
      :active-class="tab.to === 'admin' ? '' : '!bg-brand-500 !text-white'"
      exact-active-class="!bg-brand-500 !text-white"
    >
      {{ tt(tab.label) }}
    </RouterLink>
  </nav>
</template>
