<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import logo from '@/assets/logo.png'
import MenuIcon from '@/components/MenuIcon.vue'
import NotificationBell from '@/components/NotificationBell.vue'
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
const mobileLink = 'flex items-center gap-3 rounded-xl px-3 py-3 transition hover:bg-white/10'
</script>

<template>
  <header class="sticky top-0 z-30 bg-brand-700 text-white shadow-lg">
    <nav class="mx-auto flex max-w-6xl items-center gap-x-4 px-4 py-2" aria-label="Principal">
      <RouterLink :to="{ name: 'home' }" class="flex items-center gap-2" aria-label="Sport Agora - início">
        <img :src="logo" alt="" class="h-12 w-12" />
        <span class="hidden text-lg font-extrabold tracking-tight text-accent-400 sm:inline">Sport Agora</span>
      </RouterLink>

      <form class="hidden flex-1 lg:flex" role="search" @submit.prevent="submitSearch">
        <input
          v-model="search"
          type="search"
          placeholder="Buscar eventos…"
          aria-label="Buscar eventos"
          class="w-full rounded-full border-2 border-brand-400 bg-brand-500 px-4 py-2 text-sm text-white placeholder-white/70 focus:border-accent-400 focus:outline-none"
        />
      </form>

      <div class="ml-auto hidden items-center gap-3 text-sm font-semibold lg:flex">
        <template v-if="auth.isLoggedIn">
          <RouterLink v-if="auth.canOrganize" :to="{ name: 'event-new' }" :class="pill">Criar evento</RouterLink>
          <RouterLink v-else :to="{ name: 'profile' }" class="hover:text-accent-400">Seja organizador</RouterLink>
          <RouterLink :to="{ name: 'practice' }" class="hover:text-accent-400">Pratique</RouterLink>
          <RouterLink v-if="auth.isAdmin" :to="{ name: 'admin' }" class="hover:text-accent-400">Admin</RouterLink>
          <RouterLink v-if="auth.canOrganize" :to="{ name: 'my-events' }" class="hover:text-accent-400">Meus eventos</RouterLink>
          <RouterLink :to="{ name: 'my-registrations' }" class="hover:text-accent-400">Meus ingressos</RouterLink>
          <NotificationBell />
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

      <!-- celular: tema + botão hambúrguer (as 3 barras viram um X) -->
      <div class="ml-auto flex items-center gap-2 lg:hidden">
        <NotificationBell v-if="auth.isLoggedIn" />
        <ThemeToggle />
        <button
          type="button"
          class="relative grid h-10 w-10 place-items-center rounded-full border border-white/40 transition hover:bg-white/10"
          :class="menuOpen && 'bg-white/15'"
          :aria-expanded="menuOpen"
          aria-controls="mobile-menu"
          :aria-label="menuOpen ? 'Fechar menu' : 'Abrir menu'"
          @click="menuOpen = !menuOpen"
        >
          <span class="absolute h-0.5 w-5 rounded bg-current transition duration-300" :class="menuOpen ? 'rotate-45' : '-translate-y-1.5'" />
          <span class="absolute h-0.5 w-5 rounded bg-current transition duration-300" :class="menuOpen && 'scale-x-0 opacity-0'" />
          <span class="absolute h-0.5 w-5 rounded bg-current transition duration-300" :class="menuOpen ? '-rotate-45' : 'translate-y-1.5'" />
        </button>
      </div>
    </nav>

    <!-- fundo escurecido: toque fora do menu para fechar -->
    <Transition name="fade">
      <div v-if="menuOpen" class="fixed inset-x-0 bottom-0 top-16 z-10 bg-black/50 backdrop-blur-sm lg:hidden" @click="menuOpen = false" />
    </Transition>

    <Transition name="menu">
      <div
        v-if="menuOpen"
        id="mobile-menu"
        class="absolute inset-x-0 top-full z-20 max-h-[calc(100dvh-4rem)] overflow-y-auto rounded-b-3xl bg-brand-700 px-4 pb-5 pt-3 shadow-2xl lg:hidden"
      >
        <form role="search" class="relative" @submit.prevent="submitSearch">
          <MenuIcon name="search" class="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-white/70" />
          <input
            v-model="search"
            type="search"
            placeholder="Buscar eventos…"
            aria-label="Buscar eventos"
            class="w-full rounded-full border-2 border-brand-400 bg-brand-500 py-2.5 pl-11 pr-4 text-sm text-white placeholder-white/70 focus:border-accent-400 focus:outline-none"
          />
        </form>

        <template v-if="auth.isLoggedIn && auth.user">
          <RouterLink :to="{ name: 'profile' }" class="mt-4 flex items-center gap-3 rounded-2xl bg-white/10 p-3 transition hover:bg-white/15">
            <UserAvatar :icon="auth.user.icon" class="h-12 w-12 ring-2 ring-accent-400" />
            <span class="min-w-0">
              <span class="block truncate font-bold">{{ auth.user.name }}</span>
              <span class="block truncate text-xs text-white/70">{{ auth.user.email }}</span>
            </span>
          </RouterLink>
          <ul class="mt-3 space-y-1 text-base font-semibold">
            <li v-if="auth.canOrganize">
              <RouterLink :to="{ name: 'event-new' }" class="flex items-center gap-3 rounded-xl bg-accent-400 px-3 py-3 text-slate-900 shadow">
                <MenuIcon name="plus" /> Criar evento
              </RouterLink>
            </li>
            <li v-else>
              <RouterLink :to="{ name: 'profile' }" :class="mobileLink"><MenuIcon name="star" /> Seja organizador</RouterLink>
            </li>
            <li v-if="auth.isAdmin">
              <RouterLink :to="{ name: 'admin' }" :class="mobileLink"><MenuIcon name="star" /> Painel admin</RouterLink>
            </li>
            <li v-if="auth.canOrganize">
              <RouterLink :to="{ name: 'my-events' }" :class="mobileLink"><MenuIcon name="calendar" /> Meus eventos</RouterLink>
            </li>
            <li><RouterLink :to="{ name: 'my-registrations' }" :class="mobileLink"><MenuIcon name="ticket" /> Meus ingressos</RouterLink></li>
            <li><RouterLink :to="{ name: 'profile' }" :class="mobileLink"><MenuIcon name="user" /> Meu perfil</RouterLink></li>
          </ul>
          <button type="button" class="mt-3 flex w-full items-center justify-center gap-2 rounded-xl border border-white/30 py-3 font-semibold transition hover:bg-white/10" @click="logout">
            <MenuIcon name="logout" /> Sair
          </button>
        </template>
        <div v-else class="mt-4 space-y-2 text-base font-semibold">
          <RouterLink :to="{ name: 'register' }" class="flex items-center justify-center gap-2 rounded-xl bg-accent-400 py-3 text-slate-900 shadow">
            <MenuIcon name="plus" /> Criar conta
          </RouterLink>
          <RouterLink :to="{ name: 'login' }" class="flex items-center justify-center gap-2 rounded-xl border border-white/30 py-3 transition hover:bg-white/10">
            <MenuIcon name="login" /> Entrar
          </RouterLink>
        </div>
      </div>
    </Transition>
  </header>
</template>

<style scoped>
.menu-enter-active,
.menu-leave-active {
  transition:
    opacity 0.2s ease,
    transform 0.25s ease;
}
.menu-enter-from,
.menu-leave-to {
  opacity: 0;
  transform: translateY(-0.75rem);
}
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
@media (prefers-reduced-motion: reduce) {
  .menu-enter-active,
  .menu-leave-active,
  .fade-enter-active,
  .fade-leave-active {
    transition: none;
  }
}
</style>
