<script setup lang="ts">
import { tt } from '@/lib/i18n'
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '@/api'
import ErrorMessage from '@/components/ErrorMessage.vue'

// Checkout de MENTIRA, só para desenvolvimento (PAYMENT_PROVIDER=fake). Em produção quem cobra é o Mercado Pago.
const props = defineProps<{ id: number }>()
const router = useRouter()
const busy = ref(false)
const error = ref('')

async function approve() {
  busy.value = true
  error.value = ''
  try {
    await api.simulatePayment(props.id)
    await router.push({ name: 'my-registrations' })
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Não foi possível simular o pagamento')
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section class="mx-auto max-w-md text-center">
    <h1 class="text-2xl font-extrabold text-heading">{{ tt('Pagamento de teste') }}</h1>
    <p class="mt-2 text-sm text-ink-soft">
      {{ tt('Esta é uma página simulada para desenvolvimento. Nenhum dinheiro é cobrado.') }}
    </p>
    <ErrorMessage v-if="error" :message="error" class="mt-4" />
    <div class="mt-6 flex flex-col gap-3">
      <button class="btn-primary" :disabled="busy" @click="approve">{{ tt('Aprovar pagamento (simulado)') }}</button>
      <button class="btn-secondary" @click="router.push({ name: 'my-registrations' })">{{ tt('Voltar sem pagar') }}</button>
    </div>
  </section>
</template>
