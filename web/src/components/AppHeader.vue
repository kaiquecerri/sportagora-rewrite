<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import logo from '@/assets/logo.png'
import LocaleSwitch from '@/components/LocaleSwitch.vue'
import MenuIcon from '@/components/MenuIcon.vue'
import NotificationBell from '@/components/NotificationBell.vue'
import ThemeToggle from '@/components/ThemeToggle.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import { t, tt } from '@/lib/i18n'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()
const search = ref('')
const menuOpen = ref(false)
const userMenuOpen = ref(false)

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
watch(() => route.fullPath, () => {
  menuOpen.value = false
  userMenuOpen.value = false
})
function onKey(e: KeyboardEvent) {
  if (e.key === 'Escape') {
    menuOpen.value = false
    userMenuOpen.value = false
  }
}
const closeUserMenu = () => (userMenuOpen.value = false)
onMounted(() => {
  window.addEventListener('keydown', onKey)
  window.addEventListener('click', closeUserMenu)
})
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKey)
  window.removeEventListener('click', closeUserMenu)
})

const navLink = 'rounded-full px-3 py-2 transition hover:bg-white/10 hover:text-accent-400'
const menuItem = 'block px-4 py-2.5 font-medium transition hover:bg-sunken'
const pill = 'rounded-full bg-accent-400 px-4 py-2 font-bold text-slate-900 shadow hover:brightness-95'
const mobileLink = 'flex items-center gap-3 rounded-xl px-3 py-3 transition hover:bg-white/10'
</script>

<template>
  <header class="sticky top-0 z-30 bg-brand-700 text-white shadow-lg">
    <nav class="mx-auto flex max-w-[1340px] items-center gap-x-4 px-4 py-2" :aria-label="tt('Principal')">
      <RouterLink :to="{ name: 'home' }" class="flex items-center gap-2" :aria-label="tt('Sport Agora - início')">
        <img :src="logo" alt="" class="h-12 w-12" />
        <span class="hidden text-lg font-extrabold tracking-tight text-accent-400 sm:inline">Sport Agora</span>
      </RouterLink>

      <form class="hidden flex-1 lg:flex" role="search" @submit.prevent="submitSearch">
        <input
          v-model="search"
          type="search"
          :placeholder="t('nav.search_placeholder')"
          :aria-label="t('nav.search_label')"
          class="w-full rounded-full border-2 border-brand-400 bg-brand-500 px-4 py-2 text-sm text-white placeholder-white/70 focus:border-accent-400 focus:outline-none"
        />
      </form>

      <div class="ml-auto hidden items-center gap-2 text-sm font-semibold lg:flex">
        <RouterLink :to="{ name: 'practice' }" :class="navLink">{{ t('nav.practice') }}</RouterLink>
        <RouterLink :to="{ name: 'plans' }" :class="navLink">{{ t('nav.plans') }}</RouterLink>
        <template v-if="auth.isLoggedIn">
          <RouterLink v-if="auth.canOrganize" :to="{ name: 'event-new' }" :class="pill">{{ t('nav.create_event') }}</RouterLink>
          <LocaleSwitch />
          <NotificationBell />
          <!-- menu da conta -->
          <div class="relative">
            <button
              type="button"
              class="flex items-center gap-1 rounded-full p-0.5 pr-2 transition hover:bg-white/10"
              :aria-expanded="userMenuOpen"
              aria-haspopup="menu"
              :aria-label="tt('Menu da conta')"
              @click.stop="userMenuOpen = !userMenuOpen"
            >
              <UserAvatar :icon="auth.user?.icon" alt="" class="h-10 w-10 ring-2 ring-accent-400" />
              <svg viewBox="0 0 20 20" class="h-4 w-4 transition" :class="userMenuOpen && 'rotate-180'" fill="currentColor" aria-hidden="true">
                <path d="M5.5 7.5 10 12l4.5-4.5z" />
              </svg>
            </button>
            <Transition name="fade">
              <div
                v-if="userMenuOpen"
                role="menu"
                class="absolute right-0 top-full z-40 mt-2 w-60 overflow-hidden rounded-2xl bg-surface py-2 text-ink shadow-2xl ring-1 ring-black/10"
                @click.stop
              >
                <div class="border-b border-line px-4 pb-3 pt-2">
                  <p class="truncate font-bold text-heading">{{ auth.user?.name }}</p>
                  <p class="truncate text-xs text-ink-mute">{{ auth.user?.email }}</p>
                </div>
                <RouterLink role="menuitem" :to="{ name: 'profile' }" :class="menuItem">{{ t('nav.profile') }}</RouterLink>
                <RouterLink role="menuitem" :to="{ name: 'my-registrations' }" :class="menuItem">{{ t('nav.tickets') }}</RouterLink>
                <RouterLink role="menuitem" :to="{ name: 'favorites' }" :class="menuItem">{{ t('nav.favorites') }}</RouterLink>
                <div class="my-1 border-t border-line" role="separator" />
                <RouterLink v-if="auth.canOrganize" role="menuitem" :to="{ name: 'my-events' }" :class="menuItem">{{ t('nav.my_events') }}</RouterLink>
                <RouterLink v-if="auth.canOrganize" role="menuitem" :to="{ name: 'dashboard' }" :class="menuItem">{{ t('nav.organizer_panel') }}</RouterLink>
                <RouterLink v-else role="menuitem" :to="{ name: 'profile' }" :class="menuItem">{{ t('nav.become_organizer') }}</RouterLink>
                <RouterLink v-if="auth.isAdmin" role="menuitem" :to="{ name: 'admin' }" :class="menuItem">{{ t('nav.admin') }}</RouterLink>
                <div class="my-1 border-t border-line" role="separator" />
                <ThemeToggle row />
                <button role="menuitem" type="button" class="w-full border-t border-line px-4 py-2.5 text-left font-semibold text-danger hover:bg-sunken" @click="logout">
                  {{ tt('Sair') }}
                </button>
              </div>
            </Transition>
          </div>
        </template>
        <template v-else>
          <LocaleSwitch />
          <ThemeToggle />
          <RouterLink :to="{ name: 'login' }" :class="navLink">{{ t('nav.login') }}</RouterLink>
          <RouterLink :to="{ name: 'register' }" :class="pill">{{ t('nav.register') }}</RouterLink>
        </template>
      </div>

      <!-- celular: tema + botão hambúrguer (as 3 barras viram um X) -->
      <div class="ml-auto flex items-center gap-2 lg:hidden">
        <NotificationBell v-if="auth.isLoggedIn" />
        <LocaleSwitch />
        <ThemeToggle />
        <button
          type="button"
          class="relative grid h-10 w-10 place-items-center rounded-full border border-white/40 transition hover:bg-white/10"
          :class="menuOpen && 'bg-white/15'"
          :aria-expanded="menuOpen"
          aria-controls="mobile-menu"
          :aria-label="menuOpen ? tt('Fechar menu') : tt('Abrir menu')"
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
            :placeholder="t('nav.search_placeholder')"
            :aria-label="t('nav.search_label')"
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
                <MenuIcon name="plus" /> {{ t('nav.create_event') }}
              </RouterLink>
            </li>
            <li v-else>
              <RouterLink :to="{ name: 'profile' }" :class="mobileLink"><MenuIcon name="flag" /> {{ t('nav.become_organizer') }}</RouterLink>
            </li>
            <li v-if="auth.isAdmin">
              <RouterLink :to="{ name: 'admin' }" :class="mobileLink"><MenuIcon name="shield" /> {{ t('nav.admin') }}</RouterLink>
            </li>
            <li v-if="auth.canOrganize">
              <RouterLink :to="{ name: 'my-events' }" :class="mobileLink"><MenuIcon name="calendar" /> {{ t('nav.my_events') }}</RouterLink>
            </li>
            <li v-if="auth.canOrganize">
              <RouterLink :to="{ name: 'dashboard' }" :class="mobileLink"><MenuIcon name="chart" /> {{ t('nav.organizer_panel') }}</RouterLink>
            </li>
            <li><RouterLink :to="{ name: 'my-registrations' }" :class="mobileLink"><MenuIcon name="ticket" /> {{ t('nav.tickets') }}</RouterLink></li>
            <li><RouterLink :to="{ name: 'favorites' }" :class="mobileLink"><MenuIcon name="heart" /> {{ t('nav.favorites') }}</RouterLink></li>
            <li><RouterLink :to="{ name: 'practice' }" :class="mobileLink"><MenuIcon name="pin" /> {{ t('nav.practice') }}</RouterLink></li>
            <li><RouterLink :to="{ name: 'plans' }" :class="mobileLink"><MenuIcon name="diamond" /> {{ t('nav.plans') }}</RouterLink></li>
            <li><RouterLink :to="{ name: 'profile' }" :class="mobileLink"><MenuIcon name="user" /> {{ t('nav.profile') }}</RouterLink></li>
          </ul>
          <button type="button" class="mt-3 flex w-full items-center justify-center gap-2 rounded-xl border border-white/30 py-3 font-semibold transition hover:bg-white/10" @click="logout">
            <MenuIcon name="logout" /> {{ t('nav.logout') }}
          </button>
        </template>
        <div v-else class="mt-4 space-y-2 text-base font-semibold">
          <RouterLink :to="{ name: 'practice' }" :class="mobileLink"><MenuIcon name="pin" /> {{ t('nav.practice') }}</RouterLink>
          <RouterLink :to="{ name: 'plans' }" :class="mobileLink"><MenuIcon name="diamond" /> {{ t('nav.plans') }}</RouterLink>
          <RouterLink :to="{ name: 'register' }" class="flex items-center justify-center gap-2 rounded-xl bg-accent-400 py-3 text-slate-900 shadow">
            <MenuIcon name="plus" /> {{ t('nav.register') }}
          </RouterLink>
          <RouterLink :to="{ name: 'login' }" class="flex items-center justify-center gap-2 rounded-xl border border-white/30 py-3 transition hover:bg-white/10">
            <MenuIcon name="login" /> {{ t('nav.login') }}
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
