<script setup lang="ts">
import { tt } from '@/lib/i18n'
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { api } from '@/api'
import AuthLayout from '@/components/AuthLayout.vue'
import ErrorMessage from '@/components/ErrorMessage.vue'

// Telas dos links enviados por e-mail: confirmar o cadastro ou confirmar a troca de e-mail.
const props = defineProps<{ kind: 'verify' | 'change' }>()

const route = useRoute()
const token = typeof route.query.token === 'string' ? route.query.token : ''
const state = ref<'loading' | 'ok' | 'error'>(token ? 'loading' : 'error')
const error = ref(token ? '' : tt('Link incompleto. Peça um novo.'))

const texts = computed(() => ({
  verify: { title: tt('Confirmação'), ok: tt('E-mail confirmado! Sua conta está ativa.') },
  change: { title: tt('Novo e-mail'), ok: tt('Pronto! O e-mail da sua conta foi alterado.') },
}))

onMounted(async () => {
  if (!token) return
  try {
    if (props.kind === 'verify') await api.verifyEmail(token)
    else await api.confirmEmailChange(token)
    state.value = 'ok'
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Não foi possível confirmar')
    state.value = 'error'
  }
})
</script>

<template>
  <AuthLayout :title="texts[kind].title" :switch-text="tt('Ir para o login')" :switch-to="{ name: 'login' }">
    <div class="mx-auto mt-8 max-w-sm text-center">
      <p v-if="state === 'loading'" class="text-ink-soft">{{ tt('Confirmando…') }}</p>
      <p v-else-if="state === 'ok'" role="status" class="rounded-xl bg-brand-soft px-4 py-3 text-sm font-medium text-heading">
        {{ texts[kind].ok }}
      </p>
      <template v-else>
        <ErrorMessage :message="error" />
        <RouterLink v-if="kind === 'verify'" :to="{ name: 'login' }" class="mt-4 inline-block font-semibold text-heading hover:underline">
          {{ tt('Entre para pedir um novo link') }}
        </RouterLink>
      </template>
    </div>
  </AuthLayout>
</template>
