<script setup lang="ts">
import { tt } from '@/lib/i18n'
import { watch } from 'vue'
import { RouterLink } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useNotificationsStore } from '@/stores/notifications'

const auth = useAuthStore()
const store = useNotificationsStore()

watch(() => auth.isLoggedIn, (on) => (on ? store.start() : store.stop()), { immediate: true })
</script>

<template>
  <RouterLink
    :to="{ name: 'notifications' }"
    class="relative grid h-10 w-10 place-items-center rounded-full border border-white/40 transition hover:bg-white/10"
    :aria-label="store.unread ? tt('Notificações ({n} novas)', { n: store.unread }) : tt('Notificações')"
  >
    <svg viewBox="0 0 24 24" class="h-5 w-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <path d="M18 8a6 6 0 1 0-12 0c0 7-3 9-3 9h18s-3-2-3-9" />
      <path d="M13.7 21a2 2 0 0 1-3.4 0" />
    </svg>
    <span
      v-if="store.unread"
      class="absolute -right-1 -top-1 grid min-w-5 place-items-center rounded-full bg-accent-400 px-1 text-xs font-extrabold text-slate-900"
    >
      {{ store.unread > 9 ? '9+' : store.unread }}
    </span>
  </RouterLink>
</template>
