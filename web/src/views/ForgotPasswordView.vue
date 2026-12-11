<script setup lang="ts">
import { tt } from '@/lib/i18n'
import { ref } from 'vue'
import { api } from '@/api'
import AuthLayout from '@/components/AuthLayout.vue'
import ErrorMessage from '@/components/ErrorMessage.vue'

const email = ref('')
const error = ref('')
const done = ref('')
const loading = ref(false)

async function submit() {
  loading.value = true
  error.value = ''
  try {
    done.value = (await api.forgotPassword(email.value)).message
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Não foi possível enviar agora')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthLayout :title="tt('Esqueceu a senha?')" :switch-text="tt('Voltar para o login')" :switch-to="{ name: 'login' }">
    <div v-if="done" class="mx-auto mt-8 max-w-sm text-center">
      <p role="status" class="rounded-xl bg-brand-soft px-4 py-3 text-sm font-medium text-heading">{{ done }}</p>
      <p class="mt-3 text-xs text-ink-mute">{{ tt('O link vale por 1 hora. Confira também a caixa de spam.') }}</p>
    </div>
    <form v-else class="mx-auto max-w-sm" @submit.prevent="submit">
      <p class="mt-4 text-center text-sm text-ink-soft">{{ tt('Informe o e-mail da conta e enviaremos um link para criar uma nova senha.') }}</p>
      <ErrorMessage v-if="error" :message="error" class="mt-4" />
      <input v-model="email" class="auth-input" type="email" :placeholder="tt('Email')" :aria-label="tt('E-mail')" autocomplete="email" required />
      <button
        class="mt-8 w-full rounded-2xl bg-brand-500 py-3.5 text-base font-semibold text-white transition hover:bg-brand-700 disabled:opacity-60"
        :disabled="loading"
      >
        {{ loading ? tt('Enviando…') : tt('Enviar link') }}
      </button>
    </form>
  </AuthLayout>
</template>
