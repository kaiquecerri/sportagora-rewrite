<script setup lang="ts">
import { RouterLink } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

// Mesmo estilo do rodapé do original, só com o que existe neste site.
const auth = useAuthStore()
</script>

<template>
  <footer class="footer mt-12 bg-brand-700 px-4 pb-4 pt-10 text-white shadow-[0_-4px_10px_rgba(0,0,0,0.2)]">
    <section class="mx-auto mb-8 flex max-w-[1200px] flex-wrap justify-between gap-y-6">
      <aside class="w-52">
        <h4 class="mb-4 border-l-[3px] border-accent-400 pl-2 text-lg font-bold">Participe</h4>
        <ul class="space-y-3">
          <template v-if="auth.isLoggedIn">
            <li><RouterLink :to="{ name: 'profile' }" class="hover:text-accent-400">Meu perfil</RouterLink></li>
            <li v-if="auth.canOrganize"><RouterLink :to="{ name: 'my-events' }" class="hover:text-accent-400">Meus eventos</RouterLink></li>
            <li><RouterLink :to="{ name: 'my-registrations' }" class="hover:text-accent-400">Meus ingressos</RouterLink></li>
            <li v-if="!auth.canOrganize">
              <RouterLink :to="{ name: 'profile' }" class="hover:text-accent-400">Seja organizador</RouterLink>
            </li>
          </template>
          <template v-else>
            <li><RouterLink :to="{ name: 'login' }" class="hover:text-accent-400">Login</RouterLink></li>
            <li><RouterLink :to="{ name: 'register' }" class="hover:text-accent-400">Cadastre-se</RouterLink></li>
          </template>
          <li><RouterLink :to="{ name: 'home' }" class="hover:text-accent-400">Pratique</RouterLink></li>
        </ul>
      </aside>
    </section>
    <aside class="border-t border-white pt-4 text-center">
      <p class="text-sm">© SportAgora. Nenhum direito reservado.</p>
    </aside>
  </footer>
</template>
