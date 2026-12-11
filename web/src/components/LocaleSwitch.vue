<script setup lang="ts">
import { LOCALES, locale, setLocale, t, type Locale } from '@/lib/i18n'

function change(e: Event) {
  setLocale((e.target as HTMLSelectElement).value as Locale)
}
</script>

<template>
  <select
    :value="locale"
    :aria-label="t('nav.language')"
    class="rounded-full cursor-pointer border border-white/40 bg-brand-700 px-2 py-1 text-sm font-semibold text-white focus:border-accent-400 focus:outline-none"
    @change="change"
  >
    <option v-for="l in LOCALES" :key="l.code" :value="l.code" class="bg-brand-700 text-white">{{ l.code.toUpperCase() }} · {{ l.label }}</option>
  </select>
</template>
