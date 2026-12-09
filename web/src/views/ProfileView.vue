<script setup lang="ts">
import { api } from '@/api'
import ImageUpload from '@/components/ImageUpload.vue'
import { avatarSrc } from '@/lib/media'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()

const PERMISSION_LABEL = { comum: 'Participante', organizador: 'Organizador', administrador: 'Administrador' } as const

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
      <div class="flex items-end gap-4 px-6 pb-6">
        <img
          :src="avatarSrc(auth.user.icon)"
          alt="Foto de perfil"
          class="-mt-12 h-24 w-24 rounded-full border-4 border-white bg-white object-cover shadow-md"
        />
        <div class="pt-3">
          <h1 class="text-2xl font-extrabold text-brand-700">{{ auth.user.name }}</h1>
          <p class="text-sm text-slate-600">{{ auth.user.email }} · {{ PERMISSION_LABEL[auth.user.permission] }}</p>
        </div>
      </div>
    </div>

    <div class="card mt-6 space-y-6 p-6">
      <h2 class="text-lg font-bold">Personalizar perfil</h2>
      <ImageUpload
        label="Foto de perfil"
        :src="avatarSrc(auth.user.icon)"
        :removable="!!auth.user.icon"
        round
        preview-class="h-28 w-28"
        :upload="(f) => upload('icon', f)"
        :remove="() => remove('icon')"
      />
      <ImageUpload
        label="Banner"
        :src="auth.user.banner"
        :removable="!!auth.user.banner"
        preview-class="aspect-[4/1] w-72"
        :upload="(f) => upload('banner', f)"
        :remove="() => remove('banner')"
      />
      <p class="text-xs text-slate-500">JPEG, PNG ou WebP, até 5 MB. A imagem é recortada e otimizada automaticamente.</p>
    </div>
  </section>
</template>
