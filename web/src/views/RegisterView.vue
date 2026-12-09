<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import AuthLayout from '@/components/AuthLayout.vue'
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
  <AuthLayout title="Crie sua conta" switch-text="Já possuo uma conta" :switch-to="{ name: 'login' }">
    <form class="mx-auto max-w-sm" @submit.prevent="submit">
      <ErrorMessage v-if="error" :message="error" class="mt-6" />
      <input
        id="name"
        v-model="name"
        class="auth-input"
        placeholder="Nome"
        aria-label="Nome"
        autocomplete="name"
        minlength="3"
        maxlength="60"
        required
      />
      <input
        id="email"
        v-model="email"
        class="auth-input"
        type="email"
        placeholder="Email"
        aria-label="E-mail"
        autocomplete="email"
        required
      />
      <input
        id="password"
        v-model="password"
        class="auth-input"
        type="password"
        placeholder="Senha (mínimo 8 caracteres)"
        aria-label="Senha"
        autocomplete="new-password"
        minlength="8"
        maxlength="128"
        required
      />
      <button
        class="mt-10 w-full rounded-2xl bg-brand-500 py-3.5 text-base font-semibold text-white transition hover:bg-brand-700 disabled:opacity-60"
        :disabled="loading"
      >
        {{ loading ? 'Criando…' : 'Registrar' }}
      </button>
    </form>
  </AuthLayout>
</template>
