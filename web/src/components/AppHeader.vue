<script setup lang="ts">
import { ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import logo from '@/assets/logo.png'
import UserAvatar from '@/components/UserAvatar.vue'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()
const search = ref('')

function logout() {
  auth.logout()
  void router.push({ name: 'home' })
}

function submitSearch() {
  const q = search.value.trim()
  void router.push({ name: 'home', query: q ? { q } : {} })
}
</script>

<template>
  <header class="sticky top-0 z-20 bg-brand-700 text-white shadow-lg">
    <nav class="mx-auto flex max-w-6xl flex-wrap items-center gap-x-4 gap-y-2 px-4 py-2">
      <RouterLink :to="{ name: 'home' }" class="flex items-center gap-2" aria-label="Sport Agora - início">
        <img :src="logo" alt="" class="h-12 w-12" />
        <span class="hidden text-lg font-extrabold tracking-tight text-accent-400 sm:inline">Sport Agora</span>
      </RouterLink>

      <form class="order-last flex w-full flex-1 md:order-none md:w-auto" role="search" @submit.prevent="submitSearch">
        <input
          v-model="search"
          type="search"
          placeholder="Buscar eventos…"
          aria-label="Buscar eventos"
          class="w-full rounded-full border-2 border-brand-400 bg-brand-500 px-4 py-2 text-sm text-white
            placeholder-white/70 focus:border-accent-400 focus:outline-none"
        />
      </form>

      <div class="ml-auto flex items-center gap-3 text-sm font-semibold">
        <template v-if="auth.isLoggedIn">
          <RouterLink
            v-if="auth.canOrganize"
            :to="{ name: 'event-new' }"
            class="rounded-full bg-accent-400 px-4 py-2 font-bold text-slate-900 shadow hover:brightness-95"
          >
            Criar evento
          </RouterLink>
          <RouterLink v-if="!auth.canOrganize" :to="{ name: 'profile' }" class="hidden hover:text-accent-400 md:inline">
            Seja organizador
          </RouterLink>
          <RouterLink :to="{ name: 'my-registrations' }" class="hidden hover:text-accent-400 sm:inline">
            Meus ingressos
          </RouterLink>
          <RouterLink :to="{ name: 'profile' }" class="flex items-center gap-2" :title="auth.user?.name">
            <UserAvatar
              :icon="auth.user?.icon"
              alt="Meu perfil"
              class="h-10 w-10 ring-2 ring-accent-400"
            />
          </RouterLink>
          <button type="button" class="rounded-full border border-white/40 px-3 py-1 hover:bg-white/10" @click="logout">
            Sair
          </button>
        </template>
        <template v-else>
          <RouterLink :to="{ name: 'login' }" class="hover:text-accent-400">Entrar</RouterLink>
          <RouterLink
            :to="{ name: 'register' }"
            class="rounded-full bg-accent-400 px-4 py-2 font-bold text-slate-900 shadow hover:brightness-95"
          >
            Criar conta
          </RouterLink>
        </template>
      </div>
    </nav>
  </header>
</template>
