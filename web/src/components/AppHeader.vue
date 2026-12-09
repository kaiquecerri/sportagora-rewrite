<script setup lang="ts">
import { RouterLink, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()

function logout() {
  auth.logout()
  void router.push({ name: 'home' })
}
</script>

<template>
  <header class="bg-brand-900 text-white">
    <nav class="mx-auto flex max-w-5xl items-center justify-between gap-4 px-4 py-3">
      <RouterLink :to="{ name: 'home' }" class="text-lg font-extrabold tracking-tight">
        Sport<span class="text-brand-500">Agora</span>
      </RouterLink>

      <div class="flex items-center gap-4 text-sm font-medium">
        <template v-if="auth.isLoggedIn">
          <RouterLink v-if="auth.canOrganize" :to="{ name: 'event-new' }" class="hover:text-brand-100">
            Criar evento
          </RouterLink>
          <RouterLink :to="{ name: 'my-registrations' }" class="hover:text-brand-100">
            Meus ingressos
          </RouterLink>
          <span class="hidden text-brand-100 sm:inline">{{ auth.user?.name }}</span>
          <button type="button" class="rounded-lg border border-white/30 px-3 py-1 hover:bg-white/10" @click="logout">
            Sair
          </button>
        </template>
        <template v-else>
          <RouterLink :to="{ name: 'login' }" class="hover:text-brand-100">Entrar</RouterLink>
          <RouterLink
            :to="{ name: 'register' }"
            class="rounded-lg bg-brand-500 px-3 py-1 text-brand-900 hover:bg-brand-100"
          >
            Criar conta
          </RouterLink>
        </template>
      </div>
    </nav>
  </header>
</template>
