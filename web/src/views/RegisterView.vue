<script setup lang="ts">
import { ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import ErrorMessage from '@/components/ErrorMessage.vue'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()

const name = ref('')
const email = ref('')
const password = ref('')
const error = ref('')
const loading = ref(false)

async function submit() {
  loading.value = true
  error.value = ''
  try {
    await auth.signUp({ name: name.value, email: email.value, password: password.value })
    await router.push({ name: 'home' })
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Não foi possível criar a conta'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <section class="mx-auto max-w-sm">
    <h1 class="text-2xl font-extrabold">Criar conta</h1>
    <form class="card mt-6 space-y-4 p-6" @submit.prevent="submit">
      <ErrorMessage v-if="error" :message="error" />
      <div>
        <label class="label" for="name">Nome</label>
        <input id="name" v-model="name" class="input" autocomplete="name" minlength="3" maxlength="60" required />
      </div>
      <div>
        <label class="label" for="email">E-mail</label>
        <input id="email" v-model="email" class="input" type="email" autocomplete="email" required />
      </div>
      <div>
        <label class="label" for="password">Senha</label>
        <input
          id="password"
          v-model="password"
          class="input"
          type="password"
          autocomplete="new-password"
          minlength="8"
          maxlength="128"
          required
        />
        <p class="mt-1 text-xs text-slate-500">Mínimo de 8 caracteres.</p>
      </div>
      <button class="btn-primary w-full" :disabled="loading">{{ loading ? 'Criando…' : 'Criar conta' }}</button>
    </form>
    <p class="mt-4 text-center text-sm text-slate-600">
      Já tem conta?
      <RouterLink :to="{ name: 'login' }" class="font-semibold text-brand-700 hover:underline">Entrar</RouterLink>
    </p>
  </section>
</template>
