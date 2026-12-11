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
    class="rounded-full border border-white/40 bg-transparent px-2 py-1 text-sm font-semibold text-inherit focus:outline-none"
    @change="change"
  >
    <option v-for="l in LOCALES" :key="l.code" :value="l.code" class="text-slate-900">{{ l.code.toUpperCase() }} · {{ l.label }}</option>
  </select>
</template>
