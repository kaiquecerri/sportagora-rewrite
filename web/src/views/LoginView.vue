<script setup lang="ts">
import { t, tt } from '@/lib/i18n'
import { ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import AuthLayout from '@/components/AuthLayout.vue'
import ErrorMessage from '@/components/ErrorMessage.vue'
import { api, ApiError } from '@/api'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

const email = ref('')
const password = ref('')
const error = ref('')
const loading = ref(false)
const showPassword = ref(false)
const notVerified = ref(false)
const resendMsg = ref('')
const notice = route.query.changed
  ? tt('Senha alterada. Entre novamente com a nova senha.')
  : route.query.reset
    ? tt('Senha redefinida! Entre com a nova senha.')
    : ''

async function resend() {
  resendMsg.value = ''
  try {
    resendMsg.value = (await api.resendVerification(email.value)).message
  } catch (e) {
    resendMsg.value = e instanceof Error ? e.message : tt('Não foi possível reenviar agora')
  }
}

async function submit() {
  loading.value = true
  error.value = ''
  notVerified.value = false
  resendMsg.value = ''
  try {
    await auth.login(email.value, password.value)
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/'
    // só aceita caminhos internos (evita redirecionar para outro site)
    await router.push(redirect.startsWith('/') && !redirect.startsWith('//') ? redirect : '/')
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Não foi possível entrar')
    notVerified.value = e instanceof ApiError && e.status === 403
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthLayout :title="t('auth.welcome_back')" :switch-text="t('auth.no_account')" :switch-to="{ name: 'register' }">
    <form class="mx-auto max-w-sm" @submit.prevent="submit">
      <p v-if="notice" role="status" class="mt-6 rounded-xl bg-brand-soft px-3 py-2 text-sm font-medium text-heading">{{ notice }}</p>
      <ErrorMessage v-if="error" :message="error" class="mt-6" />
      <div v-if="notVerified" class="mt-2 text-sm">
        <button type="button" class="font-semibold text-heading hover:underline" @click="resend">{{ t('auth.resend') }}</button>
        <p v-if="resendMsg" role="status" class="mt-1 text-ink-soft">{{ resendMsg }}</p>
      </div>
      <input
        id="email"
        v-model="email"
        class="auth-input"
        type="email"
        :placeholder="t('auth.email')"
        :aria-label="t('auth.email')"
        autocomplete="email"
        required
      />
      <div class="relative">
        <input
          id="password"
          v-model="password"
          class="auth-input pr-20"
          :type="showPassword ? 'text' : 'password'"
          :placeholder="t('auth.password')"
          :aria-label="t('auth.password')"
          autocomplete="current-password"
          required
        />
        <button
          type="button"
          class="absolute right-3 top-1/2 mt-4 -translate-y-1/2 text-sm font-semibold text-heading hover:underline"
          :aria-pressed="showPassword"
          @click="showPassword = !showPassword"
        >
          {{ showPassword ? t('auth.hide') : t('auth.show') }}
        </button>
      </div>
      <p class="mt-3 text-right text-sm">
        <RouterLink :to="{ name: 'forgot-password' }" class="font-semibold text-heading hover:underline">{{ t('auth.forgot') }}</RouterLink>
      </p>
      <button
        class="mt-6 w-full rounded-2xl bg-brand-500 py-3.5 text-base font-semibold text-white transition hover:bg-brand-700 disabled:opacity-60"
        :disabled="loading"
      >
        {{ loading ? t('auth.connecting') : t('auth.connect') }}
      </button>
    </form>
  </AuthLayout>
</template>
