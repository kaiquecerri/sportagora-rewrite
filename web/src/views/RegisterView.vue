<script setup lang="ts">
import { ref } from 'vue'
import AuthLayout from '@/components/AuthLayout.vue'
import ErrorMessage from '@/components/ErrorMessage.vue'
import { api } from '@/api'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()

const name = ref('')
const email = ref('')
const password = ref('')
const birthDate = ref('')

// data máxima aceita: quem faz 14 anos hoje
const maxBirth = (() => {
  const d = new Date()
  d.setFullYear(d.getFullYear() - 14)
  return d.toISOString().slice(0, 10)
})()
const error = ref('')
const loading = ref(false)
const sent = ref('')
const resendMsg = ref('')

async function resend() {
  resendMsg.value = ''
  try {
    resendMsg.value = (await api.resendVerification(email.value)).message
  } catch (e) {
    resendMsg.value = e instanceof Error ? e.message : 'Não foi possível reenviar agora'
  }
}

async function submit() {
  loading.value = true
  error.value = ''
  try {
    sent.value = await auth.signUp({ name: name.value, email: email.value, password: password.value, birth_date: birthDate.value })
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Não foi possível criar a conta'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthLayout title="Crie sua conta" switch-text="Já possuo uma conta" :switch-to="{ name: 'login' }">
    <div v-if="sent" class="mx-auto mt-8 max-w-sm text-center">
      <p role="status" class="rounded-xl bg-brand-soft px-4 py-3 text-sm font-medium text-heading">{{ sent }}</p>
      <p class="mt-3 text-xs text-ink-mute">O link vale por 24 horas. Confira também a caixa de spam.</p>
      <button type="button" class="mt-4 text-sm font-semibold text-heading hover:underline" @click="resend">Não recebi o e-mail</button>
      <p v-if="resendMsg" role="status" class="mt-2 text-sm text-ink-soft">{{ resendMsg }}</p>
    </div>
    <form v-else class="mx-auto max-w-sm" @submit.prevent="submit">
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
        placeholder="Senha"
        aria-label="Senha"
        autocomplete="new-password"
        minlength="8"
        maxlength="128"
        required
      />
      <p class="mt-1 text-xs text-ink-mute">Mínimo de 8 caracteres. Evite senhas comuns ou parecidas com seu e-mail.</p>
      <div>
        <input
          id="birth"
          v-model="birthDate"
          class="auth-input"
          type="date"
          aria-label="Data de nascimento"
          :max="maxBirth"
          required
        />
        <p class="mt-1 text-xs text-ink-mute">Data de nascimento. É preciso ter pelo menos 14 anos.</p>
      </div>
      <button
        class="mt-10 w-full rounded-2xl bg-brand-500 py-3.5 text-base font-semibold text-white transition hover:bg-brand-700 disabled:opacity-60"
        :disabled="loading"
      >
        {{ loading ? 'Criando…' : 'Registrar' }}
      </button>
    </form>
  </AuthLayout>
</template>
