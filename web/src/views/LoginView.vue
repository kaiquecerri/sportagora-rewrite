<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AuthLayout from '@/components/AuthLayout.vue'
import ErrorMessage from '@/components/ErrorMessage.vue'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

const email = ref('')
const password = ref('')
const error = ref('')
const loading = ref(false)
const showPassword = ref(false)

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
  <AuthLayout title="Bem-vindo de volta!" switch-text="Ainda não possuo uma conta" :switch-to="{ name: 'register' }">
    <form class="mx-auto max-w-sm" @submit.prevent="submit">
      <ErrorMessage v-if="error" :message="error" class="mt-6" />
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
      <div class="relative">
        <input
          id="password"
          v-model="password"
          class="auth-input pr-20"
          :type="showPassword ? 'text' : 'password'"
          placeholder="Senha"
          aria-label="Senha"
          autocomplete="current-password"
          required
        />
        <button
          type="button"
          class="absolute right-3 top-1/2 mt-4 -translate-y-1/2 text-sm font-semibold text-brand-700 hover:underline"
          :aria-pressed="showPassword"
          @click="showPassword = !showPassword"
        >
          {{ showPassword ? 'Ocultar' : 'Mostrar' }}
        </button>
      </div>
      <button
        class="mt-10 w-full rounded-2xl bg-brand-500 py-3.5 text-base font-semibold text-white transition hover:bg-brand-700 disabled:opacity-60"
        :disabled="loading"
      >
        {{ loading ? 'Conectando…' : 'Conectar-se' }}
      </button>
    </form>
  </AuthLayout>
</template>
