<script setup lang="ts">
import { tt } from '@/lib/i18n'
import { onMounted, reactive, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { api, type AccountStatus, type AdminUser, type Permission } from '@/api'
import AdminNav from '@/components/AdminNav.vue'
import ErrorMessage from '@/components/ErrorMessage.vue'
import Pager from '@/components/Pager.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import { confirmDialog } from '@/lib/confirm'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()

const LIMIT = 10
const users = ref<AdminUser[]>([])
const total = ref(0)
const offset = ref(0)
const loading = ref(true)
const error = ref('')
const filters = reactive({ q: '', permission: '' as Permission | '', status: '' as AccountStatus | '' })

const roleLabel = { comum: tt('Comum'), organizador: tt('Organizador'), administrador: tt('Administrador') }
const statusLabel = { ativada: tt('Ativa'), desativada: tt('Desativada'), excluida: tt('Excluída') }

async function load() {
  loading.value = true
  error.value = ''
  try {
    const page = await api.adminUsers({ ...filters, limit: LIMIT, offset: offset.value })
    users.value = page.items
    total.value = page.total
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Erro ao carregar usuários')
  } finally {
    loading.value = false
  }
}

function search() {
  offset.value = 0
  void load()
}

function go(next: number) {
  offset.value = next
  void load()
}

async function remove(user: AdminUser) {
  const ok = await confirmDialog({
    title: tt('Excluir usuário'),
    message: tt('Excluir {name} ({email})? A pessoa perde o acesso e os eventos dela saem do ar. Esta ação não pode ser desfeita.', { name: user.name, email: user.email }),
    confirmText: tt('Excluir'),
    danger: true,
  })
  if (!ok) return
  try {
    await api.adminDeleteUser(user.id)
    await load()
  } catch (e) {
    error.value = e instanceof Error ? e.message : tt('Não foi possível excluir')
  }
}

onMounted(load)
</script>

<template>
  <section>
    <div class="flex flex-wrap items-center justify-between gap-3">
      <h1 class="text-2xl font-extrabold text-heading">{{ tt('Usuários') }}</h1>
      <RouterLink :to="{ name: 'admin-user-new' }" class="btn-primary">{{ tt('+ Novo usuário') }}</RouterLink>
    </div>
    <AdminNav class="mt-4" />

    <form class="card grid gap-3 p-4 sm:grid-cols-[1fr_auto_auto_auto]" @submit.prevent="search">
      <input v-model="filters.q" class="input" type="search" :placeholder="tt('Nome ou e-mail')" :aria-label="tt('Buscar usuário')" maxlength="100" />
      <select v-model="filters.permission" class="input" :aria-label="tt('Tipo')">
        <option value="">{{ tt('Todos os tipos') }}</option>
        <option value="comum">{{ tt('Comum') }}</option>
        <option value="organizador">{{ tt('Organizador') }}</option>
        <option value="administrador">{{ tt('Administrador') }}</option>
      </select>
      <select v-model="filters.status" class="input" :aria-label="tt('Situação')">
        <option value="">{{ tt('Ativas e desativadas') }}</option>
        <option value="ativada">{{ tt('Só ativas') }}</option>
        <option value="desativada">{{ tt('Só desativadas') }}</option>
        <option value="excluida">{{ tt('Excluídas') }}</option>
      </select>
      <button class="btn-primary">{{ tt('Buscar') }}</button>
    </form>

    <ErrorMessage v-if="error" :message="error" class="mt-4" />
    <div v-if="loading" class="mt-6 space-y-3" aria-busy="true">
      <div v-for="n in 4" :key="n" class="h-16 animate-pulse rounded-2xl bg-sunken" />
    </div>
    <p v-else-if="users.length === 0" class="mt-6 rounded-2xl border-2 border-dashed border-line-strong p-10 text-center text-ink-mute">
      {{ tt('Nenhum usuário encontrado.') }}
    </p>
    <ul v-else class="mt-4 space-y-3">
      <li v-for="u in users" :key="u.id" class="card flex flex-wrap items-center gap-3 p-4">
        <UserAvatar :icon="u.icon" class="h-12 w-12" />
        <div class="min-w-0 flex-1">
          <RouterLink :to="{ name: 'admin-user', params: { id: u.id } }" class="block truncate font-bold text-heading hover:underline">{{ u.name }}</RouterLink>
          <p class="truncate text-sm text-ink-soft">{{ u.email }}</p>
          <p class="mt-1 flex flex-wrap gap-2 text-xs">
            <span class="rounded-full bg-accent-400 px-2 py-0.5 font-bold text-slate-900">{{ tt(roleLabel[u.permission] ?? "") }}</span>
            <span class="rounded-full bg-sunken px-2 py-0.5 font-semibold text-ink-soft">{{ tt(statusLabel[u.status] ?? "") }}</span>
            <span v-if="!u.email_verified_at" class="rounded-full bg-danger-bg px-2 py-0.5 font-semibold text-danger">{{ tt('E-mail não confirmado') }}</span>
            <span class="text-ink-mute">{{ tt('{a} eventos · {b} ingressos', { a: u.events_count, b: u.registrations_count }) }}</span>
          </p>
        </div>
        <div v-if="u.status !== 'excluida'" class="flex gap-2">
          <RouterLink :to="{ name: 'admin-user', params: { id: u.id } }" class="btn-secondary">{{ tt('Editar') }}</RouterLink>
          <button v-if="u.id !== auth.user?.id" class="btn-danger" @click="remove(u)">{{ tt('Excluir') }}</button>
        </div>
      </li>
    </ul>
    <Pager :total="total" :limit="LIMIT" :offset="offset" @go="go" />
  </section>
</template>
