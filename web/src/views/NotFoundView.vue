<script setup lang="ts">
import { tt } from '@/lib/i18n'
import { RouterLink } from 'vue-router'
</script>

<template>
  <section class="py-16 text-center">
    <p class="text-5xl font-extrabold text-heading">404</p>
    <p class="mt-2 text-ink-soft">{{ tt('Essa página não existe.') }}</p>
    <RouterLink :to="{ name: 'home' }" class="btn-primary mt-6">{{ tt('Voltar para os eventos') }}</RouterLink>
  </section>
</template>
