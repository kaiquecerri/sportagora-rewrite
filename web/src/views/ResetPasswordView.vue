<script setup lang="ts">
import { tt } from '@/lib/i18n'
import { ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { api } from '@/api'
import AuthLayout from '@/components/AuthLayout.vue'
import ErrorMessage from '@/components/ErrorMessage.vue'

const route = useRoute()
const router = useRouter()
const token = typeof route.query.token === 'string' ? route.query.token : ''

const password = ref('')
const confirm = ref('')
const showPassword = ref(false)
const error = ref('')
const loading = ref(false)

async function submit() {
  error.value = ''
  if (password.value !== confirm.value) {
    error.value = tt('A confirmação não é igual à nova senha.')
    return
  }
  loading.value = true
  try {
    await api.resetPassword(token, password.value)
    await router.push({ name: 'login', query: { reset: '1' } })
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Não foi possível redefinir a senha')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthLayout :title="tt('Nova senha')" :switch-text="tt('Voltar para o login')" :switch-to="{ name: 'login' }">
    <div v-if="!token" class="mx-auto mt-8 max-w-sm text-center">
      <ErrorMessage :message="tt('Link incompleto. Peça um novo para redefinir a senha.')" />
      <RouterLink :to="{ name: 'forgot-password' }" class="mt-4 inline-block font-semibold text-heading hover:underline">{{ tt('Pedir novo link') }}</RouterLink>
    </div>
    <form v-else class="mx-auto max-w-sm" @submit.prevent="submit">
      <ErrorMessage v-if="error" :message="error" class="mt-6" />
      <div class="relative">
        <input
          v-model="password"
          class="auth-input pr-20"
          :type="showPassword ? 'text' : 'password'"
          :placeholder="tt('Nova senha (mínimo 8 caracteres)')"
          :aria-label="tt('Nova senha')"
          autocomplete="new-password"
          minlength="8"
          maxlength="128"
          required
        />
        <button
          type="button"
          class="absolute right-3 top-1/2 mt-4 -translate-y-1/2 text-sm font-semibold text-heading hover:underline"
          :aria-pressed="showPassword"
          @click="showPassword = !showPassword"
        >
          {{ showPassword ? 'Ocultar' : tt('Mostrar') }}
        </button>
      </div>
      <input
        v-model="confirm"
        class="auth-input"
        :type="showPassword ? 'text' : 'password'"
        :placeholder="tt('Confirmar nova senha')"
        :aria-label="tt('Confirmar nova senha')"
        autocomplete="new-password"
        minlength="8"
        maxlength="128"
        required
      />
      <p class="mt-2 text-xs text-ink-mute">{{ tt('Evite senhas comuns ou parecidas com seu e-mail.') }}</p>
      <button
        class="mt-8 w-full rounded-2xl bg-brand-500 py-3.5 text-base font-semibold text-white transition hover:bg-brand-700 disabled:opacity-60"
        :disabled="loading"
      >
        {{ loading ? tt('Salvando…') : tt('Salvar nova senha') }}
      </button>
    </form>
  </AuthLayout>
</template>
