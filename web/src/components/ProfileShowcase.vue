<script setup lang="ts">
import { tt } from '@/lib/i18n'
import { computed, onMounted, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { api, type PublicProfile } from '@/api'
import ErrorMessage from '@/components/ErrorMessage.vue'
import Pager from '@/components/Pager.vue'
import { formatDateTime } from '@/lib/format'
import { usePaged } from '@/lib/paged'

// Vitrine do usuário: selos, fotos postadas e histórico. É a mesma que qualquer pessoa vê no perfil público.
const props = defineProps<{ userId: number }>()
const profile = ref<PublicProfile | null>(null)
const error = ref('')
const history = computed(() => profile.value?.history ?? [])
const { visible: historyPage, offset, total, go } = usePaged(history, 8)

async function load() {
  error.value = ''
  try {
    profile.value = await api.publicProfile(props.userId)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Não foi possível carregar o perfil'
  }
}

onMounted(load)
watch(() => props.userId, load)
defineExpose({ profile })
</script>

<template>
  <div>
    <ErrorMessage v-if="error" :message="error" />
    <template v-if="profile">
      <section class="card mt-6 space-y-3 p-6">
        <h2 class="text-lg font-bold">{{ tt('Selos de participação') }}</h2>
        <p class="text-sm text-ink-soft">{{ profile.events_attended }} evento{{ profile.events_attended === 1 ? '' : 's' }} com presença confirmada.</p>
        <div class="flex flex-wrap gap-3">
          <div
            v-for="b in profile.badges"
            :key="b.threshold"
            class="flex w-28 flex-col items-center gap-1 rounded-xl border p-3 text-center"
            :class="b.unlocked ? 'border-accent-400 bg-accent-50 dark:bg-accent-400/10' : 'border-line opacity-40'"
          >
            <span class="text-3xl" aria-hidden="true">{{ b.icon }}</span>
            <span class="text-xs font-semibold text-heading">{{ b.name }}</span>
            <span class="text-xs text-ink-mute">{{ b.threshold }} evento{{ b.threshold > 1 ? 's' : '' }}</span>
          </div>
        </div>
      </section>

      <slot />

      <section class="card mt-6 space-y-3 p-6">
        <h2 class="text-lg font-bold">{{ tt('Fotos postadas') }}</h2>
        <p v-if="profile.photos.length === 0" class="text-sm text-ink-mute">{{ tt('Nenhuma foto por aqui ainda.') }}</p>
        <ul v-else class="grid grid-cols-2 gap-3 sm:grid-cols-3">
          <li v-for="p in profile.photos" :key="p.path">
            <img :src="p.path" :alt="`Foto em ${p.target_name}`" class="aspect-[4/3] w-full rounded-xl object-cover" loading="lazy" />
            <RouterLink
              :to="p.kind === 'event' ? { name: 'event', params: { id: p.target_id } } : { name: 'practice' }"
              class="mt-1 block truncate text-xs text-ink-soft hover:underline"
            >{{ p.target_name }}</RouterLink>
          </li>
        </ul>
      </section>

      <section class="card mt-6 space-y-3 p-6">
        <h2 class="text-lg font-bold">{{ tt('Histórico de participação') }}</h2>
        <p v-if="profile.history.length === 0" class="text-sm text-ink-mute">{{ tt('Ainda sem eventos com presença confirmada.') }}</p>
        <ul v-else class="divide-y divide-line text-sm">
          <li v-for="h in historyPage" :key="h.event_id" class="flex flex-wrap items-center justify-between gap-2 py-2">
            <RouterLink :to="{ name: 'event', params: { id: h.event_id } }" class="font-semibold text-heading hover:underline">{{ h.title }}</RouterLink>
            <span class="text-ink-mute">{{ h.sport }} · {{ formatDateTime(h.starts_at) }}</span>
          </li>
        </ul>
        <Pager :total="total" :limit="8" :offset="offset" @go="go" />
      </section>
    </template>
  </div>
</template>
