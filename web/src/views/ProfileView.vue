<script setup lang="ts">
import { reactive, ref } from 'vue'
import { api } from '@/api'
import ErrorMessage from '@/components/ErrorMessage.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import ImageUpload from '@/components/ImageUpload.vue'
import { avatarSrc } from '@/lib/media'
import { RouterLink } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()

// ---------- dados pessoais ----------
const profile = reactive({
  name: auth.user?.name ?? '',
  email: auth.user?.email ?? '',
  birthDate: auth.user?.birth_date ?? '',
})
const profileMsg = ref('')
const profileError = ref('')
const profileBusy = ref(false)

async function saveProfile() {
  profileBusy.value = true
  profileError.value = ''
  profileMsg.value = ''
  try {
    const user = await api.updateMe({
      name: profile.name,
      email: profile.email,
      // data vazia = não alterar (a API não apaga a data de nascimento)
      ...(profile.birthDate && { birth_date: profile.birthDate }),
    })
    auth.setUser(user)
    profileMsg.value = 'Dados atualizados.'
  } catch (e) {
    profileError.value = e instanceof Error ? e.message : 'Não foi possível salvar os dados'
  } finally {
    profileBusy.value = false
  }
}

// ---------- senha ----------
const pw = reactive({ current: '', next: '', confirm: '' })
const pwMsg = ref('')
const pwError = ref('')
const pwBusy = ref(false)

async function savePassword() {
  pwMsg.value = ''
  pwError.value = ''
  if (pw.next !== pw.confirm) {
    pwError.value = 'A confirmação não é igual à nova senha.'
    return
  }
  pwBusy.value = true
  try {
    await api.changePassword(pw.current, pw.next)
    pw.current = pw.next = pw.confirm = ''
    pwMsg.value = 'Senha alterada.'
  } catch (e) {
    pwError.value = e instanceof Error ? e.message : 'Não foi possível alterar a senha'
  } finally {
    pwBusy.value = false
  }
}

const organizerError = ref('')
const organizerBusy = ref(false)

async function becomeOrganizer() {
  organizerBusy.value = true
  organizerError.value = ''
  try {
    auth.setUser(await api.becomeOrganizer())
  } catch (e) {
    organizerError.value = e instanceof Error ? e.message : 'Não foi possível ativar agora'
  } finally {
    organizerBusy.value = false
  }
}

async function upload(field: 'icon' | 'banner', file: File) {
  auth.setUser(await api.uploadMyImage(field, file))
}

async function remove(field: 'icon' | 'banner') {
  auth.setUser(await api.removeMyImage(field))
}
</script>

<template>
  <section v-if="auth.user" class="mx-auto max-w-3xl">
    <div class="card overflow-hidden">
      <div class="aspect-[4/1] w-full bg-gradient-to-br from-brand-700 to-brand-400">
        <img v-if="auth.user.banner" :src="auth.user.banner" alt="Banner do perfil" class="h-full w-full object-cover" />
      </div>
      <div class="px-6 pb-6">
        <UserAvatar
          :icon="auth.user.icon"
          alt="Foto de perfil"
          class="-mt-14 block h-28 w-28 ring-4 ring-surface"
        />
        <h1 class="mt-3 text-2xl font-extrabold text-heading">{{ auth.user.name }}</h1>
        <p class="text-sm text-ink-soft">{{ auth.user.email }}</p>
      </div>
    </div>

    <div v-if="!auth.canOrganize" class="card mt-6 border-l-8 border-accent-400 p-6">
      <h2 class="text-lg font-bold text-heading">Quer criar seus próprios eventos?</h2>
      <p class="mt-1 text-sm text-ink-soft">
        Vire organizador para publicar eventos, definir ingressos e acompanhar as inscrições. Por enquanto é gratuito
        e vale na hora.
      </p>
      <ErrorMessage v-if="organizerError" :message="organizerError" class="mt-3" />
      <button class="btn-primary mt-4" :disabled="organizerBusy" @click="becomeOrganizer">
        {{ organizerBusy ? 'Ativando…' : 'Quero ser organizador' }}
      </button>
    </div>
    <p v-else-if="auth.user.permission === 'organizador'" class="mt-6 rounded-2xl bg-surface p-4 text-sm text-ink-soft shadow-md">
      Você é organizador: já pode <RouterLink :to="{ name: 'event-new' }" class="font-semibold text-heading underline">criar eventos</RouterLink>.
    </p>

    <form class="card mt-6 space-y-4 p-6" @submit.prevent="saveProfile">
      <h2 class="text-lg font-bold">Dados pessoais</h2>
      <ErrorMessage v-if="profileError" :message="profileError" />
      <p v-if="profileMsg" role="status" class="rounded-xl bg-brand-soft px-3 py-2 text-sm font-medium text-heading">{{ profileMsg }}</p>
      <div>
        <label class="label" for="p-name">Nome</label>
        <input id="p-name" v-model="profile.name" class="input" minlength="3" maxlength="60" required />
      </div>
      <div>
        <label class="label" for="p-email">E-mail</label>
        <input id="p-email" v-model="profile.email" class="input" type="email" autocomplete="email" required />
      </div>
      <div>
        <label class="label" for="p-birth">Data de nascimento</label>
        <input id="p-birth" v-model="profile.birthDate" class="input sm:max-w-56" type="date" :max="new Date().toISOString().slice(0, 10)" />
      </div>
      <button class="btn-primary" :disabled="profileBusy">{{ profileBusy ? 'Salvando…' : 'Salvar dados' }}</button>
    </form>

    <form class="card mt-6 space-y-4 p-6" @submit.prevent="savePassword">
      <h2 class="text-lg font-bold">Alterar senha</h2>
      <ErrorMessage v-if="pwError" :message="pwError" />
      <p v-if="pwMsg" role="status" class="rounded-xl bg-brand-soft px-3 py-2 text-sm font-medium text-heading">{{ pwMsg }}</p>
      <div>
        <label class="label" for="pw-current">Senha atual</label>
        <input id="pw-current" v-model="pw.current" class="input" type="password" autocomplete="current-password" required />
      </div>
      <div class="grid gap-4 sm:grid-cols-2">
        <div>
          <label class="label" for="pw-new">Nova senha</label>
          <input id="pw-new" v-model="pw.next" class="input" type="password" autocomplete="new-password" minlength="8" maxlength="128" required />
        </div>
        <div>
          <label class="label" for="pw-confirm">Confirmar nova senha</label>
          <input id="pw-confirm" v-model="pw.confirm" class="input" type="password" autocomplete="new-password" minlength="8" maxlength="128" required />
        </div>
      </div>
      <p class="text-xs text-ink-mute">Mínimo de 8 caracteres.</p>
      <button class="btn-primary" :disabled="pwBusy">{{ pwBusy ? 'Salvando…' : 'Alterar senha' }}</button>
    </form>

    <div class="card mt-6 space-y-6 p-6">
      <h2 class="text-lg font-bold">Personalizar perfil</h2>
      <ImageUpload
        label="Foto de perfil"
        :src="avatarSrc(auth.user.icon)"
        :removable="!!auth.user.icon"
        round
        :aspect="1"
        :output-width="512"
        preview-class="h-28 w-28"
        :upload="(f) => upload('icon', f)"
        :remove="() => remove('icon')"
      />
      <ImageUpload
        label="Banner"
        :src="auth.user.banner"
        :removable="!!auth.user.banner"
        :aspect="4"
        :output-width="1600"
        preview-class="aspect-[4/1] w-72"
        :upload="(f) => upload('banner', f)"
        :remove="() => remove('banner')"
      />
      <p class="text-xs text-ink-mute">JPEG, PNG ou WebP, até 5 MB. A imagem é recortada e otimizada automaticamente.</p>
    </div>
  </section>
</template>
