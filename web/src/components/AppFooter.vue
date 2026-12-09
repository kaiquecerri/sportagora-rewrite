<script setup lang="ts">
import { RouterLink } from 'vue-router'

// Mesma estrutura e textos do rodapé do site original.
const REPO = 'https://github.com/SportAgora/SportAgoraWebSite'
const INSTAGRAM = 'https://www.instagram.com/sport__agora/'
</script>

<template>
  <footer class="footer mt-12 bg-brand-700 px-4 pb-4 pt-10 text-white shadow-[0_-4px_10px_rgba(0,0,0,0.2)]">
    <section class="mx-auto mb-8 flex max-w-[1200px] flex-wrap justify-between gap-y-6">
      <aside class="w-52">
        <h4 class="mb-4 border-l-[3px] border-accent-400 pl-2 text-lg font-bold">Participe</h4>
        <ul class="space-y-3">
          <li><RouterLink :to="{ name: 'login' }" class="hover:text-accent-400">Login</RouterLink></li>
          <li><RouterLink :to="{ name: 'register' }" class="hover:text-accent-400">Cadastre-se</RouterLink></li>
          <li><RouterLink :to="{ name: 'profile' }" class="hover:text-accent-400">Ver Planos</RouterLink></li>
          <li><RouterLink :to="{ name: 'home' }" class="hover:text-accent-400">Pratique</RouterLink></li>
        </ul>
      </aside>

      <aside class="w-52">
        <h4 class="mb-4 border-l-[3px] border-accent-400 pl-2 text-lg font-bold">Organizadores</h4>
        <ul class="space-y-3">
          <li><a :href="REPO" target="_blank" rel="noopener" class="hover:text-accent-400">Sobre a Plataforma</a></li>
        </ul>
      </aside>

      <aside class="w-52">
        <h4 class="mb-4 border-l-[3px] border-accent-400 pl-2 text-lg font-bold">Empresa</h4>
        <ul class="space-y-3">
          <li><a :href="REPO" target="_blank" rel="noopener" class="hover:text-accent-400">Quem Somos</a></li>
          <li><a :href="REPO" target="_blank" rel="noopener" class="hover:text-accent-400">Política de Privacidade</a></li>
        </ul>
      </aside>

      <aside class="w-52">
        <h4 class="mb-4 border-l-[3px] border-accent-400 pl-2 text-lg font-bold">Conecte-se</h4>
        <ul class="space-y-3">
          <li>
            <a :href="INSTAGRAM" target="_blank" rel="noopener" aria-label="Instagram SportAgora" class="hover:text-accent-400">
              Instagram
            </a>
          </li>
        </ul>
      </aside>
    </section>
    <aside class="border-t border-white pt-4 text-center">
      <p class="text-sm">© SportAgora. Nenhum direito reservado.</p>
    </aside>
  </footer>
</template>
