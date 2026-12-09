<script setup lang="ts">
import { ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import ErrorMessage from '@/components/ErrorMessage.vue'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

const email = ref('')
const password = ref('')
const error = ref('')
const loading = ref(false)

async function submit() {
  loading.value = true
  error.value = ''
  try {
    await auth.login(email.value, password.value)
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/'
    // só aceita caminhos internos (evita redirecionar para outro site)
    await router.push(redirect.startsWith('/') && !redirect.startsWith('//') ? redirect : '/')
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Não foi possível entrar'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <section class="mx-auto max-w-sm">
    <h1 class="text-2xl font-extrabold">Entrar</h1>
    <form class="card mt-6 space-y-4 p-6" @submit.prevent="submit">
      <ErrorMessage v-if="error" :message="error" />
      <div>
        <label class="label" for="email">E-mail</label>
        <input id="email" v-model="email" class="input" type="email" autocomplete="email" required />
      </div>
      <div>
        <label class="label" for="password">Senha</label>
        <input id="password" v-model="password" class="input" type="password" autocomplete="current-password" required />
      </div>
      <button class="btn-primary w-full" :disabled="loading">{{ loading ? 'Entrando…' : 'Entrar' }}</button>
    </form>
    <p class="mt-4 text-center text-sm text-slate-600">
      Não tem conta?
      <RouterLink :to="{ name: 'register' }" class="font-semibold text-brand-700 hover:underline">Cadastre-se</RouterLink>
    </p>
  </section>
</template>
