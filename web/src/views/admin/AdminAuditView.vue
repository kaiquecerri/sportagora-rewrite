<script setup lang="ts">
import { tt } from '@/lib/i18n'
import { onMounted, ref } from 'vue'
import { api, type AuditItem } from '@/api'
import AdminNav from '@/components/AdminNav.vue'
import ErrorMessage from '@/components/ErrorMessage.vue'
import Pager from '@/components/Pager.vue'
import { formatDateTime } from '@/lib/format'

const LIMIT = 20
const items = ref<AuditItem[]>([])
const total = ref(0)
const offset = ref(0)
const loading = ref(true)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    const page = await api.adminAudit(LIMIT, offset.value)
    items.value = page.items
    total.value = page.total
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Erro ao carregar o log')
  } finally {
    loading.value = false
  }
}

function go(next: number) {
  offset.value = next
  void load()
}

onMounted(load)
</script>

<template>
  <section>
    <h1 class="text-2xl font-extrabold text-heading">{{ tt('Auditoria') }}</h1>
    <AdminNav class="mt-4" />
    <p class="mt-4 text-sm text-ink-soft">{{ tt('Registro das ações feitas por administradores, da mais recente para a mais antiga.') }}</p>
    <ErrorMessage v-if="error" :message="error" class="mt-4" />
    <p v-else-if="!loading && items.length === 0" class="mt-6 text-center text-ink-mute">{{ tt('Nada registrado ainda.') }}</p>
    <ul v-else class="mt-4 space-y-2">
      <li v-for="a in items" :key="a.id" class="card flex flex-wrap items-baseline justify-between gap-2 p-3 text-sm">
        <span>
          <strong class="text-heading">{{ a.actor_name ?? tt('Conta removida') }}</strong>
          · <code>{{ a.action }}</code> · {{ a.target_type }} <span v-if="a.target_id">#{{ a.target_id }}</span>
          <span v-if="a.detail" class="text-ink-mute"> — {{ a.detail }}</span>
        </span>
        <span class="text-xs text-ink-mute">{{ formatDateTime(a.created_at) }}</span>
      </li>
    </ul>
    <Pager :total="total" :limit="LIMIT" :offset="offset" @go="go" />
  </section>
</template>
