<script setup lang="ts">
import { RouterLink } from 'vue-router'
</script>

<template>
  <section class="py-16 text-center">
    <p class="text-5xl font-extrabold text-brand-600">404</p>
    <p class="mt-2 text-slate-600">Essa página não existe.</p>
    <RouterLink :to="{ name: 'home' }" class="btn-primary mt-6">Voltar para os eventos</RouterLink>
  </section>
</template>
