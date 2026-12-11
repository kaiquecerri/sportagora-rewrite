<script setup lang="ts">
import { tt } from '@/lib/i18n'
import { RouterView } from 'vue-router'
import ConfirmDialog from '@/components/ConfirmDialog.vue'
import AppFooter from '@/components/AppFooter.vue'
import AppHeader from '@/components/AppHeader.vue'
</script>

<template>
  <div class="flex min-h-screen flex-col">
    <a href="#conteudo" class="sr-only z-50 rounded-full bg-accent-400 px-4 py-2 font-bold text-slate-900 focus:not-sr-only focus:fixed focus:left-4 focus:top-4">{{ tt('Pular para o conteúdo') }}</a>
    <AppHeader />
    <main id="conteudo" tabindex="-1" class="mx-auto min-h-[85vh] w-full max-w-[1340px] flex-1 px-4 py-8 focus:outline-none">
      <RouterView />
    </main>
    <AppFooter />
    <ConfirmDialog />
  </div>
</template>
