<script setup lang="ts">
import { RouterLink, type RouteLocationRaw } from 'vue-router'
import pessoaDireita from '@/assets/pessoa-direita.png'
import pessoaEsquerda from '@/assets/pessoa-esquerda.png'

// Layout de login/cadastro no estilo do original: cartão branco central, título grande,
// link para a outra tela e as duas ilustrações nas laterais (somem em telas pequenas).
defineProps<{ title: string; switchText: string; switchTo: RouteLocationRaw }>()
</script>

<template>
  <div class="flex items-center justify-center gap-6 py-4">
    <img :src="pessoaEsquerda" alt="" class="hidden h-80 self-end lg:block" />
    <section class="w-full max-w-xl rounded-[10px] bg-surface px-6 py-10 shadow-[0_0_20px_0_rgba(0,0,0,0.12)] sm:px-14">
      <article class="text-center">
        <h1 class="text-3xl font-bold text-ink sm:text-4xl">{{ title }}</h1>
      </article>
      <slot />
      <div class="mx-auto mt-6 max-w-sm border-t border-line pt-5 text-center">
        <RouterLink :to="switchTo" class="btn-secondary w-full py-3">{{ switchText }}</RouterLink>
      </div>
    </section>
    <img :src="pessoaDireita" alt="" class="hidden h-80 self-end lg:block" />
  </div>
</template>
