<script setup lang="ts">
// Ícones do menu (traços simples, mesma família visual).
defineProps<{ name: 'plus' | 'star' | 'calendar' | 'ticket' | 'user' | 'login' | 'logout' | 'search' }>()

const paths: Record<string, string> = {
  plus: 'M12 5v14M5 12h14',
  star: 'M12 3l2.6 5.6 6.1.7-4.5 4.2 1.2 6L12 16.6 6.6 19.5l1.2-6L3.3 9.3l6.1-.7z',
  calendar: 'M7 3v4M17 3v4M4 9h16M5 5h14a1 1 0 011 1v13a1 1 0 01-1 1H5a1 1 0 01-1-1V6a1 1 0 011-1z',
  ticket: 'M4 8a2 2 0 002-2h12a2 2 0 002 2v2a2 2 0 000 4v2a2 2 0 00-2 2H6a2 2 0 00-2-2v-2a2 2 0 000-4zM14 6v12',
  user: 'M12 12a4 4 0 100-8 4 4 0 000 8zM4 20a8 8 0 0116 0',
  login: 'M10 17l5-5-5-5M15 12H4M14 4h5a1 1 0 011 1v14a1 1 0 01-1 1h-5',
  logout: 'M14 17l5-5-5-5M19 12H8M10 4H5a1 1 0 00-1 1v14a1 1 0 001 1h5',
  search: 'M11 18a7 7 0 100-14 7 7 0 000 14zM21 21l-5-5',
}
</script>

<template>
  <svg viewBox="0 0 24 24" class="h-5 w-5 shrink-0" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path :d="paths[name]" />
  </svg>
</template>
