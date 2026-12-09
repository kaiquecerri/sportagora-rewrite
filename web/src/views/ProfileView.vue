<script setup lang="ts">
import { ref } from 'vue'
import { api } from '@/api'
import ErrorMessage from '@/components/ErrorMessage.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import ImageUpload from '@/components/ImageUpload.vue'
import { avatarSrc } from '@/lib/media'
import { RouterLink } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()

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
          class="-mt-14 block h-28 w-28 ring-4 ring-white"
        />
        <h1 class="mt-3 text-2xl font-extrabold text-brand-700">{{ auth.user.name }}</h1>
        <p class="text-sm text-slate-600">{{ auth.user.email }}</p>
      </div>
    </div>

    <div v-if="!auth.canOrganize" class="card mt-6 border-l-8 border-accent-400 p-6">
      <h2 class="text-lg font-bold text-brand-700">Quer criar seus próprios eventos?</h2>
      <p class="mt-1 text-sm text-slate-600">
        Vire organizador para publicar eventos, definir ingressos e acompanhar as inscrições. Por enquanto é gratuito
        e vale na hora.
      </p>
      <ErrorMessage v-if="organizerError" :message="organizerError" class="mt-3" />
      <button class="btn-primary mt-4" :disabled="organizerBusy" @click="becomeOrganizer">
        {{ organizerBusy ? 'Ativando…' : 'Quero ser organizador' }}
      </button>
    </div>
    <p v-else-if="auth.user.permission === 'organizador'" class="mt-6 rounded-2xl bg-white p-4 text-sm text-slate-700 shadow-md">
      Você é organizador: já pode <RouterLink :to="{ name: 'event-new' }" class="font-semibold text-brand-700 underline">criar eventos</RouterLink>.
    </p>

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
      <p class="text-xs text-slate-500">JPEG, PNG ou WebP, até 5 MB. A imagem é recortada e otimizada automaticamente.</p>
    </div>
  </section>
</template>
