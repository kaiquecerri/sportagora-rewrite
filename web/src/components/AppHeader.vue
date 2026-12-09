<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import logo from '@/assets/logo.png'
import ThemeToggle from '@/components/ThemeToggle.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()
const search = ref('')
const menuOpen = ref(false)

function logout() {
  menuOpen.value = false
  auth.logout()
  void router.push({ name: 'home' })
}

function submitSearch() {
  const q = search.value.trim()
  menuOpen.value = false
  void router.push({ name: 'home', query: q ? { q } : {} })
}

// Fecha o menu ao navegar e com Esc.
watch(() => route.fullPath, () => (menuOpen.value = false))
function onKey(e: KeyboardEvent) {
  if (e.key === 'Escape') menuOpen.value = false
}
onMounted(() => window.addEventListener('keydown', onKey))
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))

const pill = 'rounded-full bg-accent-400 px-4 py-2 font-bold text-slate-900 shadow hover:brightness-95'
const mobileLink = 'block rounded-xl px-3 py-3 hover:bg-white/10'
</script>

<template>
  <header class="sticky top-0 z-20 bg-brand-700 text-white shadow-lg">
    <nav class="mx-auto flex max-w-6xl items-center gap-x-4 px-4 py-2" aria-label="Principal">
      <RouterLink :to="{ name: 'home' }" class="flex items-center gap-2" aria-label="Sport Agora - início">
        <img :src="logo" alt="" class="h-12 w-12" />
        <span class="hidden text-lg font-extrabold tracking-tight text-accent-400 sm:inline">Sport Agora</span>
      </RouterLink>

      <form class="hidden flex-1 md:flex" role="search" @submit.prevent="submitSearch">
        <input
          v-model="search"
          type="search"
          placeholder="Buscar eventos…"
          aria-label="Buscar eventos"
          class="w-full rounded-full border-2 border-brand-400 bg-brand-500 px-4 py-2 text-sm text-white placeholder-white/70 focus:border-accent-400 focus:outline-none"
        />
      </form>

      <div class="ml-auto hidden items-center gap-3 text-sm font-semibold md:flex">
        <template v-if="auth.isLoggedIn">
          <RouterLink v-if="auth.canOrganize" :to="{ name: 'event-new' }" :class="pill">Criar evento</RouterLink>
          <RouterLink v-else :to="{ name: 'profile' }" class="hover:text-accent-400">Seja organizador</RouterLink>
          <RouterLink :to="{ name: 'my-registrations' }" class="hover:text-accent-400">Meus ingressos</RouterLink>
          <RouterLink :to="{ name: 'profile' }" :title="auth.user?.name">
            <UserAvatar :icon="auth.user?.icon" alt="Meu perfil" class="h-10 w-10 ring-2 ring-accent-400" />
          </RouterLink>
          <button type="button" class="rounded-full border border-white/40 px-3 py-1 hover:bg-white/10" @click="logout">Sair</button>
        </template>
        <template v-else>
          <RouterLink :to="{ name: 'login' }" class="hover:text-accent-400">Entrar</RouterLink>
          <RouterLink :to="{ name: 'register' }" :class="pill">Criar conta</RouterLink>
        </template>
        <ThemeToggle />
      </div>

      <!-- celular: tema + botão hambúrguer -->
      <div class="ml-auto flex items-center gap-2 md:hidden">
        <ThemeToggle />
        <button
          type="button"
          class="grid h-10 w-10 place-items-center rounded-full border border-white/40 hover:bg-white/10"
          :aria-expanded="menuOpen"
          aria-controls="mobile-menu"
          :aria-label="menuOpen ? 'Fechar menu' : 'Abrir menu'"
          @click="menuOpen = !menuOpen"
        >
          <svg viewBox="0 0 24 24" class="h-6 w-6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true">
            <path v-if="menuOpen" d="M6 6l12 12M18 6L6 18" />
            <path v-else d="M4 7h16M4 12h16M4 17h16" />
          </svg>
        </button>
      </div>
    </nav>

    <div v-if="menuOpen" id="mobile-menu" class="border-t border-white/20 px-4 pb-4 pt-3 md:hidden">
      <form role="search" @submit.prevent="submitSearch">
        <input
          v-model="search"
          type="search"
          placeholder="Buscar eventos…"
          aria-label="Buscar eventos"
          class="w-full rounded-full border-2 border-brand-400 bg-brand-500 px-4 py-2 text-sm text-white placeholder-white/70 focus:border-accent-400 focus:outline-none"
        />
      </form>
      <ul class="mt-3 text-base font-semibold">
        <template v-if="auth.isLoggedIn">
          <li v-if="auth.user" class="flex items-center gap-3 px-3 pb-2">
            <UserAvatar :icon="auth.user.icon" class="h-10 w-10 ring-2 ring-accent-400" />
            <span class="truncate">{{ auth.user.name }}</span>
          </li>
          <li v-if="auth.canOrganize"><RouterLink :to="{ name: 'event-new' }" :class="mobileLink">Criar evento</RouterLink></li>
          <li v-else><RouterLink :to="{ name: 'profile' }" :class="mobileLink">Seja organizador</RouterLink></li>
          <li><RouterLink :to="{ name: 'my-registrations' }" :class="mobileLink">Meus ingressos</RouterLink></li>
          <li><RouterLink :to="{ name: 'profile' }" :class="mobileLink">Meu perfil</RouterLink></li>
          <li><button type="button" :class="[mobileLink, 'w-full text-left']" @click="logout">Sair</button></li>
        </template>
        <template v-else>
          <li><RouterLink :to="{ name: 'login' }" :class="mobileLink">Entrar</RouterLink></li>
          <li><RouterLink :to="{ name: 'register' }" :class="mobileLink">Criar conta</RouterLink></li>
        </template>
      </ul>
    </div>
  </header>
</template>
