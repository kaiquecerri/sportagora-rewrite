<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { api, type AdminUser, type Permission } from '@/api'
import AdminNav from '@/components/AdminNav.vue'
import ErrorMessage from '@/components/ErrorMessage.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import { useAuthStore } from '@/stores/auth'

// Mesma tela para criar (sem id) e editar (com id).
const props = defineProps<{ id?: number }>()
const router = useRouter()
const auth = useAuthStore()

const editing = props.id !== undefined
const user = ref<AdminUser | null>(null)
const form = reactive({
  name: '',
  email: '',
  birth_date: '',
  permission: 'comum' as Permission,
  status: 'ativada' as 'ativada' | 'desativada',
  password: '',
})
const loading = ref(editing)
const busy = ref(false)
const error = ref('')
const msg = ref('')
const isSelf = () => user.value?.id === auth.user?.id

onMounted(async () => {
  if (!editing) return
  try {
    user.value = await api.adminUser(props.id!)
    Object.assign(form, {
      name: user.value.name,
      email: user.value.email,
      birth_date: user.value.birth_date ?? '',
      permission: user.value.permission,
      status: user.value.status === 'desativada' ? 'desativada' : 'ativada',
    })
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Usuário não encontrado'
  } finally {
    loading.value = false
  }
})

async function submit() {
  busy.value = true
  error.value = ''
  msg.value = ''
  try {
    if (!editing) {
      await api.adminCreateUser({
        name: form.name,
        email: form.email,
        password: form.password,
        permission: form.permission,
        ...(form.birth_date && { birth_date: form.birth_date }),
      })
      await router.push({ name: 'admin-users' })
      return
    }
    user.value = await api.adminUpdateUser(props.id!, {
      name: form.name,
      email: form.email,
      permission: form.permission,
      status: form.status,
      ...(form.birth_date && { birth_date: form.birth_date }),
      ...(form.password && { password: form.password }),
    })
    form.password = ''
    msg.value = 'Alterações salvas.'
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Não foi possível salvar'
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section>
    <RouterLink :to="{ name: 'admin-users' }" class="text-sm text-heading hover:underline">← Usuários</RouterLink>
    <h1 class="mt-2 text-2xl font-extrabold text-heading">{{ editing ? 'Editar usuário' : 'Novo usuário' }}</h1>
    <AdminNav class="mt-4" />

    <p v-if="loading" class="text-ink-mute">Carregando…</p>
    <ErrorMessage v-else-if="editing && !user" :message="error" />
    <form v-else class="card max-w-2xl space-y-4 p-6" @submit.prevent="submit">
      <div v-if="user" class="flex items-center gap-3">
        <UserAvatar :icon="user.icon" class="h-14 w-14" />
        <p class="text-sm text-ink-soft">
          {{ user.events_count }} eventos criados · {{ user.registrations_count }} ingressos ·
          <span v-if="user.email_verified_at">e-mail confirmado</span><span v-else class="font-semibold text-danger">e-mail não confirmado</span>
        </p>
      </div>
      <ErrorMessage v-if="error" :message="error" />
      <p v-if="msg" role="status" class="rounded-xl bg-brand-soft px-3 py-2 text-sm font-medium text-heading">{{ msg }}</p>
      <div>
        <label class="label" for="u-name">Nome</label>
        <input id="u-name" v-model="form.name" class="input" minlength="3" maxlength="60" required />
      </div>
      <div>
        <label class="label" for="u-email">E-mail</label>
        <input id="u-email" v-model="form.email" class="input" type="email" maxlength="100" required />
        <p v-if="editing" class="mt-1 text-xs text-ink-mute">Trocar o e-mail aqui já o marca como confirmado.</p>
      </div>
      <div class="grid gap-4 sm:grid-cols-2">
        <div>
          <label class="label" for="u-birth">Data de nascimento</label>
          <input id="u-birth" v-model="form.birth_date" class="input" type="date" />
        </div>
        <div>
          <label class="label" for="u-perm">Tipo de conta</label>
          <select id="u-perm" v-model="form.permission" class="input" :disabled="isSelf()">
            <option value="comum">Comum</option>
            <option value="organizador">Organizador</option>
            <option value="administrador">Administrador</option>
          </select>
        </div>
      </div>
      <div v-if="editing">
        <label class="label" for="u-status">Situação</label>
        <select id="u-status" v-model="form.status" class="input sm:max-w-56" :disabled="isSelf()">
          <option value="ativada">Ativa</option>
          <option value="desativada">Desativada (sem acesso)</option>
        </select>
        <p v-if="isSelf()" class="mt-1 text-xs text-ink-mute">Você não pode mudar o próprio tipo de conta nem a situação.</p>
      </div>
      <div>
        <label class="label" for="u-pw">{{ editing ? 'Nova senha (deixe em branco para manter)' : 'Senha' }}</label>
        <input id="u-pw" v-model="form.password" class="input" type="password" autocomplete="new-password" minlength="8" maxlength="128" :required="!editing" />
        <p class="mt-1 text-xs text-ink-mute">Mínimo de 8 caracteres, nada óbvio. Ao trocar a senha de alguém, as sessões dessa pessoa são encerradas.</p>
      </div>
      <button class="btn-primary" :disabled="busy">{{ busy ? 'Salvando…' : editing ? 'Salvar alterações' : 'Criar usuário' }}</button>
    </form>
  </section>
</template>
