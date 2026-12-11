<script setup lang="ts">
import { locale, tt } from '@/lib/i18n'
import { ref } from 'vue'
import ProfileShowcase from '@/components/ProfileShowcase.vue'
import UserAvatar from '@/components/UserAvatar.vue'

defineProps<{ id: number }>()
const showcase = ref<InstanceType<typeof ProfileShowcase> | null>(null)
</script>

<template>
  <section class="mx-auto max-w-3xl">
    <div v-if="showcase?.profile" class="card overflow-hidden">
      <div class="aspect-[4/1] w-full bg-gradient-to-br from-brand-700 to-brand-400">
        <img v-if="showcase.profile.banner" :src="showcase.profile.banner" alt="" class="h-full w-full object-cover" />
      </div>
      <div class="px-6 pb-6">
        <UserAvatar :icon="showcase.profile.icon" alt="" class="-mt-14 block h-28 w-28 ring-4 ring-surface" />
        <h1 class="mt-3 text-2xl font-extrabold text-heading">{{ showcase.profile.name }}</h1>
        <p class="text-sm text-ink-soft">{{ tt('Membro desde {date}', { date: new Date(showcase.profile.member_since).toLocaleDateString(({ pt: 'pt-BR', en: 'en-US', es: 'es-ES' } as const)[locale], { month: 'long', year: 'numeric' }) }) }}</p>
      </div>
    </div>
    <ProfileShowcase :key="id" ref="showcase" :user-id="id" />
  </section>
</template>
