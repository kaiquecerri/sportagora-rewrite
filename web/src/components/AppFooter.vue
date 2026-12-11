<script setup lang="ts">
import { RouterLink } from 'vue-router'
import logo from '@/assets/logo.png'
import { t, tt } from '@/lib/i18n'
import { useAuthStore } from '@/stores/auth'

// Rodapé no estilo do original, só com o que existe neste site.
const auth = useAuthStore()
const year = new Date().getFullYear()
const link = 'inline-block text-white/85 transition hover:translate-x-0.5 hover:text-accent-400'
const heading = 'mb-4 border-l-[3px] border-accent-400 pl-2 text-lg font-bold'

function toTop() {
  window.scrollTo({ top: 0, behavior: 'smooth' })
}
</script>

<template>
  <footer class="mt-10 bg-brand-700 text-white shadow-[0_-4px_10px_rgba(0,0,0,0.2)]">
    <!-- faixa de destaque no topo -->
    <div class="h-1 bg-gradient-to-r from-accent-400 via-brand-400 to-accent-400" />

    <div class="mx-auto grid max-w-[1340px] gap-6 px-4 pb-5 pt-7 sm:grid-cols-2 sm:gap-10 lg:grid-cols-[1.4fr_1fr_1fr]">
      <section>
        <RouterLink :to="{ name: 'home' }" class="inline-flex items-center gap-3" :aria-label="tt('Sport Agora - início')">
          <img :src="logo" alt="" class="h-12 w-12" />
          <span class="text-2xl font-extrabold tracking-tight text-accent-400">Sport Agora</span>
        </RouterLink>
        <p class="mt-4 max-w-xs text-sm leading-relaxed text-white/80">
          {{ t('footer.tagline') }}
        </p>
      </section>

      <nav :aria-label="tt('Rodapé: participe')">
        <h2 :class="heading">{{ t('footer.join') }}</h2>
        <ul class="space-y-2">
          <template v-if="auth.isLoggedIn">
            <li><RouterLink :to="{ name: 'profile' }" :class="link">{{ t('nav.profile') }}</RouterLink></li>
            <li v-if="auth.canOrganize"><RouterLink :to="{ name: 'my-events' }" :class="link">{{ t('nav.my_events') }}</RouterLink></li>
            <li><RouterLink :to="{ name: 'my-registrations' }" :class="link">{{ t('nav.tickets') }}</RouterLink></li>
            <li v-if="!auth.canOrganize"><RouterLink :to="{ name: 'profile' }" :class="link">{{ t('nav.become_organizer') }}</RouterLink></li>
          </template>
          <template v-else>
            <li><RouterLink :to="{ name: 'login' }" :class="link">{{ t('nav.login') }}</RouterLink></li>
            <li><RouterLink :to="{ name: 'register' }" :class="link">{{ t('nav.signup') }}</RouterLink></li>
          </template>
        </ul>
      </nav>

      <nav :aria-label="tt('Rodapé: explore')">
        <h2 :class="heading">{{ t('footer.explore') }}</h2>
        <ul class="space-y-3">
          <li><RouterLink :to="{ name: 'home' }" :class="link">{{ t('nav.events') }}</RouterLink></li>
          <li><RouterLink :to="{ name: 'practice' }" :class="link">{{ t('nav.practice') }}</RouterLink></li>
          <li><RouterLink :to="{ name: 'plans' }" :class="link">{{ t('nav.plans') }}</RouterLink></li>
          <li v-if="auth.canOrganize"><RouterLink :to="{ name: 'event-new' }" :class="link">{{ t('nav.create_event') }}</RouterLink></li>
          <li v-if="auth.isAdmin"><RouterLink :to="{ name: 'admin' }" :class="link">{{ t('nav.admin') }}</RouterLink></li>
        </ul>
      </nav>
    </div>

    <div class="border-t border-white/20">
      <div class="mx-auto flex max-w-[1340px] flex-wrap items-center justify-between gap-3 px-4 py-4 text-sm text-white/80">
        <p>
          © {{ year }} SportAgora. {{ tt('Nenhum direito reservado.') }} ·
          <RouterLink :to="{ name: 'terms' }" class="underline hover:text-accent-400">{{ t('footer.terms') }}</RouterLink> ·
          <RouterLink :to="{ name: 'privacy' }" class="underline hover:text-accent-400">{{ t('footer.privacy') }}</RouterLink>
        </p>
        <button
          type="button"
          class="inline-flex items-center gap-1 rounded-full border border-white/30 px-3 py-1 transition hover:bg-white/10 hover:text-accent-400"
          @click="toTop"
        >
          {{ t('footer.top') }}
          <svg viewBox="0 0 24 24" class="h-4 w-4" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M12 19V5M5 12l7-7 7 7" />
          </svg>
        </button>
      </div>
    </div>
  </footer>
</template>
