<script setup lang="ts">
import { ref } from 'vue'
import { initialTheme, saveTheme, type Theme } from '@/lib/theme'
import { t, tt } from '@/lib/i18n'

defineProps<{ row?: boolean }>()
const theme = ref<Theme>(initialTheme())

function toggle() {
  theme.value = theme.value === 'dark' ? 'light' : 'dark'
  saveTheme(theme.value)
}
</script>

<template>
  <button
    v-if="row"
    type="button"
    role="menuitem"
    class="flex w-full items-center justify-between px-4 py-2.5 text-left font-medium transition hover:bg-sunken"
    @click.stop="toggle"
  >
    <span>{{ t('nav.dark_mode') }}</span>
    <span
      class="relative inline-flex h-5 w-9 items-center rounded-full transition"
      :class="theme === 'dark' ? 'bg-accent-400' : 'bg-line'"
      aria-hidden="true"
    >
      <span class="absolute h-4 w-4 rounded-full bg-white shadow transition-all" :class="theme === 'dark' ? 'left-[1.125rem]' : 'left-0.5'" />
    </span>
  </button>
  <button
    v-else
    type="button"
    class="grid h-10 w-10 place-items-center rounded-full border border-white/40 hover:bg-white/10"
    :aria-label="theme === 'dark' ? tt('Ativar modo claro') : tt('Ativar modo escuro')"
    :title="theme === 'dark' ? tt('Modo claro') : tt('Modo escuro')"
    @click="toggle"
  >
    <svg v-if="theme === 'light'" viewBox="0 0 24 24" class="h-5 w-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true">
      <circle cx="12" cy="12" r="4" />
      <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
    </svg>
    <svg v-else viewBox="0 0 24 24" class="h-5 w-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z" />
    </svg>
  </button>
</template>
