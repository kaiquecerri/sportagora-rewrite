<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { api, type Registration, type RegistrationStatus } from '@/api'
import ErrorMessage from '@/components/ErrorMessage.vue'
import { formatDateTime, formatMoney } from '@/lib/format'

const registrations = ref<Registration[]>([])
const loading = ref(true)
const error = ref('')
const actionError = ref('')

const badge: Record<RegistrationStatus, string> = {
  pendente: 'bg-amber-100 text-amber-800',
  pago: 'bg-brand-100 text-brand-700',
  usado: 'bg-slate-200 text-slate-700',
}

async function load() {
  try {
    registrations.value = await api.myRegistrations()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Erro ao carregar seus ingressos'
  } finally {
    loading.value = false
  }
}

async function cancel(registration: Registration) {
  if (!window.confirm(`Cancelar a inscrição em "${registration.event_title}"?`)) return
  actionError.value = ''
  try {
    await api.cancelRegistration(registration.id)
    registrations.value = registrations.value.filter((r) => r.id !== registration.id)
  } catch (e) {
    actionError.value = e instanceof Error ? e.message : 'Não foi possível cancelar'
  }
}

onMounted(load)
</script>

<template>
  <section>
    <h1 class="text-2xl font-extrabold">Meus ingressos</h1>
    <ErrorMessage v-if="error" :message="error" class="mt-4" />
    <ErrorMessage v-if="actionError" :message="actionError" class="mt-4" />
    <p v-if="loading" class="mt-4 text-slate-500">Carregando…</p>

    <p v-else-if="!error && registrations.length === 0" class="mt-6 rounded-xl border border-dashed border-slate-300 p-10 text-center text-slate-500">
      Você ainda não tem inscrições.
      <RouterLink :to="{ name: 'home' }" class="font-semibold text-brand-700 hover:underline">Ver eventos</RouterLink>
    </p>

    <ul v-else class="mt-6 space-y-3">
      <li v-for="r in registrations" :key="r.id" class="card flex flex-wrap items-center justify-between gap-3 p-4">
        <div>
          <RouterLink :to="{ name: 'event', params: { id: r.event_id } }" class="font-semibold hover:underline">
            {{ r.event_title }}
          </RouterLink>
          <p class="text-sm first-letter:uppercase text-slate-500">{{ formatDateTime(r.event_starts_at) }} · {{ r.ticket_name }}</p>
        </div>
        <div class="flex items-center gap-3">
          <span v-if="r.price_paid !== null" class="text-sm font-semibold">{{ formatMoney(r.price_paid) }}</span>
          <span class="rounded-full px-2.5 py-0.5 text-xs font-semibold capitalize" :class="badge[r.status]">
            {{ r.status }}
          </span>
          <button v-if="r.status !== 'usado'" class="btn-danger" @click="cancel(r)">Cancelar</button>
        </div>
      </li>
    </ul>
  </section>
</template>
