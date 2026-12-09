<script setup lang="ts">
import { RouterLink } from 'vue-router'
import logo from '@/assets/logo.png'
</script>

<template>
  <footer class="mt-12 bg-brand-700 text-white shadow-[0_-4px_10px_rgba(0,0,0,0.15)]">
    <div class="mx-auto grid max-w-6xl gap-8 px-4 py-10 sm:grid-cols-3">
      <div>
        <img :src="logo" alt="Sport Agora" class="h-16 w-16" />
        <p class="mt-3 text-sm text-white/80">Encontre eventos esportivos, inscreva-se e viva o esporte.</p>
      </div>
      <div>
        <h4 class="border-l-4 border-accent-400 pl-2 font-bold">Navegação</h4>
        <ul class="mt-3 space-y-1 text-sm text-white/80">
          <li><RouterLink :to="{ name: 'home' }" class="hover:text-accent-400">Eventos</RouterLink></li>
          <li><RouterLink :to="{ name: 'my-registrations' }" class="hover:text-accent-400">Meus ingressos</RouterLink></li>
          <li><RouterLink :to="{ name: 'profile' }" class="hover:text-accent-400">Meu perfil</RouterLink></li>
        </ul>
      </div>
      <div>
        <h4 class="border-l-4 border-accent-400 pl-2 font-bold">Projeto</h4>
        <p class="mt-3 text-sm text-white/80">
          Reescrita do Sport Agora com FastAPI, PostgreSQL, Vue 3 e deploy na AWS.
        </p>
      </div>
    </div>
    <p class="border-t border-white/20 py-4 text-center text-xs text-white/70">
      © {{ new Date().getFullYear() }} Sport Agora
    </p>
  </footer>
</template>
