<script setup lang="ts">
import { tt } from '@/lib/i18n'
import { onMounted, reactive, ref } from 'vue'
import ProfileShowcase from '@/components/ProfileShowcase.vue'
import { api, type ReferralInfo } from '@/api'
import ErrorMessage from '@/components/ErrorMessage.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import ImageUpload from '@/components/ImageUpload.vue'
import { avatarSrc } from '@/lib/media'
import { confirmDialog } from '@/lib/confirm'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()
const tab = ref<'perfil' | 'editar'>(route.query.tab === 'editar' ? 'editar' : 'perfil')

function setTab(next: 'perfil' | 'editar') {
  tab.value = next
  void router.replace({ query: next === 'editar' ? { tab: 'editar' } : {} })
}

// ---------- LGPD: baixar dados e excluir conta ----------
const lgpdBusy = ref(false)
const lgpdError = ref('')
const deletePassword = ref('')

// ---------- indicação com recompensa ----------
const referral = ref<ReferralInfo | null>(null)
const referralCopied = ref(false)
const referralLink = ref('')

onMounted(async () => {
  try {
    referral.value = await api.getMyReferral()
    referralLink.value = `${window.location.origin}/register?ref=${referral.value.code}`
  } catch {
    // o cartão de indicação é opcional: o resto do perfil funciona sem ele
  }
})


async function copyReferralLink() {
  await navigator.clipboard.writeText(referralLink.value)
  referralCopied.value = true
  setTimeout(() => (referralCopied.value = false), 2000)
}

async function downloadData() {
  lgpdBusy.value = true
  lgpdError.value = ''
  try {
    const data = await api.exportMyData()
    const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }))
    const a = document.createElement('a')
    a.href = url
    a.download = 'meus-dados-sportagora.json'
    a.click()
    URL.revokeObjectURL(url)
  } catch (e) {
    lgpdError.value = e instanceof Error ? e.message : tt('Não foi possível baixar seus dados')
  } finally {
    lgpdBusy.value = false
  }
}

async function deleteAccount() {
  lgpdError.value = ''
  const ok = await confirmDialog({
    title: tt('Excluir minha conta'),
    message: tt('Seus dados pessoais serão apagados e você perde o acesso na hora. Eventos criados por você saem do ar. Isso não pode ser desfeito.'),
    confirmText: tt('Excluir minha conta'),
    danger: true,
  })
  if (!ok) return
  lgpdBusy.value = true
  try {
    await api.deleteMyAccount(deletePassword.value)
    auth.logout()
    await router.push({ name: 'home' })
  } catch (e) {
    lgpdError.value = e instanceof Error ? e.message : tt('Não foi possível excluir a conta')
  } finally {
    lgpdBusy.value = false
  }
}

// ---------- dados pessoais ----------
const profile = reactive({
  name: auth.user?.name ?? '',
  birthDate: auth.user?.birth_date ?? '',
})
const maxBirth = (() => {
  const d = new Date()
  d.setFullYear(d.getFullYear() - 14)
  return d.toISOString().slice(0, 10)
})()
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
      // data vazia = não alterar (a API não apaga a data de nascimento)
      ...(profile.birthDate && { birth_date: profile.birthDate }),
    })
    auth.setUser(user)
    profileMsg.value = tt('Dados atualizados.')
  } catch (e) {
    profileError.value = e instanceof Error ? e.message : tt('Não foi possível salvar os dados')
  } finally {
    profileBusy.value = false
  }
}

// ---------- e-mail (exige senha e confirmação no endereço novo) ----------
const mail = reactive({ next: '', password: '' })
const mailMsg = ref('')
const mailError = ref('')
const mailBusy = ref(false)

async function requestEmailChange() {
  mailBusy.value = true
  mailMsg.value = ''
  mailError.value = ''
  try {
    mailMsg.value = (await api.requestEmailChange(mail.next, mail.password)).message
    mail.next = mail.password = ''
  } catch (e) {
    mailError.value = e instanceof Error ? e.message : tt('Não foi possível pedir a troca')
  } finally {
    mailBusy.value = false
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
    pwError.value = tt('A confirmação não é igual à nova senha.')
    return
  }
  pwBusy.value = true
  try {
    await api.changePassword(pw.current, pw.next)
    // trocar a senha encerra todas as sessões abertas, inclusive esta: volta para o login
    auth.logout()
    await router.push({ name: 'login', query: { changed: '1' } })
    return
  } catch (e) {
    pwError.value = e instanceof Error ? e.message : tt('Não foi possível alterar a senha')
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
    organizerError.value = e instanceof Error ? e.message : tt('Não foi possível ativar agora')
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
        <img v-if="auth.user.banner" :src="auth.user.banner" :alt="tt('Banner do perfil')" class="h-full w-full object-cover" />
      </div>
      <div class="px-6 pb-6">
        <UserAvatar
          :icon="auth.user.icon"
          :alt="tt('Foto de perfil')"
          class="-mt-14 block h-28 w-28 ring-4 ring-surface"
        />
        <h1 class="mt-3 text-2xl font-extrabold text-heading">{{ auth.user.name }}</h1>
        <p class="text-sm text-ink-soft">{{ auth.user.email }}</p>
      </div>
    </div>

    <div class="mt-6 flex gap-2 border-b border-line" role="tablist" :aria-label="tt('Perfil')">
      <button
        v-for="item in [['perfil', tt('Meu perfil')], ['editar', tt('Editar perfil')]]"
        :key="item[0]"
        type="button"
        role="tab"
        :aria-selected="tab === item[0]"
        class="-mb-px border-b-2 px-4 py-2 text-sm font-semibold transition"
        :class="tab === item[0] ? 'border-brand-500 text-heading' : 'border-transparent text-ink-mute hover:text-heading'"
        @click="setTab(item[0] as 'perfil' | 'editar')"
      >{{ item[1] }}</button>
    </div>

    <div v-if="tab === 'perfil'">
      <p class="mt-4 text-sm text-ink-soft">
        {{ tt('É assim que as outras pessoas veem você:') }}
        <RouterLink :to="{ name: 'public-profile', params: { id: auth.user.id } }" class="font-semibold text-heading underline">{{ tt('abrir meu perfil público') }}</RouterLink>
      </p>
      <ProfileShowcase :user-id="auth.user.id">
        <section class="card mt-6 space-y-3 p-6">
          <h2 class="text-lg font-bold">{{ tt('🎁 Indique e ganhe') }}</h2>
          <p class="text-sm text-ink-soft">
            {{ tt('Compartilhe seu link. Quando um amigo se cadastra e paga o primeiro ingresso, vocês dois ganham') }}
            <strong>R$ 10</strong> {{ tt('de crédito para usar em qualquer ingresso pago.') }}
          </p>
          <p v-if="referral" class="text-sm font-medium text-heading">{{ tt('Crédito disponível: R$ {n}', { n: referral.credits_available }) }}</p>
          <div class="flex flex-wrap items-center gap-2">
            <input class="input flex-1 sm:max-w-sm" readonly :value="referralLink" @click="($event.target as HTMLInputElement).select()" />
            <button type="button" class="btn-secondary" @click="copyReferralLink">{{ referralCopied ? tt('Copiado!') : tt('Copiar link') }}</button>
          </div>
        </section>
    
      </ProfileShowcase>
    </div>

    <template v-else>
    <div v-if="!auth.canOrganize" class="card mt-6 border-l-8 border-accent-400 p-6">
      <h2 class="text-lg font-bold text-heading">{{ tt('Quer criar seus próprios eventos?') }}</h2>
      <p class="mt-1 text-sm text-ink-soft">
        {{ tt('Vire organizador para publicar eventos, definir ingressos e acompanhar as inscrições. Por enquanto é gratuito e vale na hora.') }}
      </p>
      <ErrorMessage v-if="organizerError" :message="organizerError" class="mt-3" />
      <button class="btn-primary mt-4" :disabled="organizerBusy" @click="becomeOrganizer">
        {{ organizerBusy ? tt('Ativando…') : tt('Quero ser organizador') }}
      </button>
    </div>
    <p v-else-if="auth.user.permission === 'organizador'" class="mt-6 rounded-2xl bg-surface p-4 text-sm text-ink-soft shadow-md">
      {{ tt('Você é organizador: já pode') }} <RouterLink :to="{ name: 'event-new' }" class="font-semibold text-heading underline">{{ tt('criar eventos') }}</RouterLink>.
    </p>

    <nav class="mt-6 flex flex-wrap gap-2 text-sm font-semibold" :aria-label="tt('Seções do perfil')">
      <a v-for="s in [['perfil', tt('Meu perfil')], ['dados', tt('Dados')], ['email', tt('E-mail')], ['senha', tt('Senha')], ['privacidade', tt('Privacidade')]]" :key="s[0]" :href="`#${s[0]}`" class="rounded-full bg-sunken px-3 py-1.5 text-ink-soft hover:bg-brand-soft hover:text-heading">{{ s[1] }}</a>
    </nav>

    <div id="perfil" class="card mt-4 scroll-mt-20 space-y-6 p-6">
      <h2 class="text-lg font-bold">{{ tt('Personalizar perfil') }}</h2>
      <ImageUpload
        :label="tt('Foto de perfil')"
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
        :label="tt('Banner')"
        :src="auth.user.banner"
        :removable="!!auth.user.banner"
        :aspect="4"
        :output-width="1600"
        preview-class="aspect-[4/1] w-72"
        :upload="(f) => upload('banner', f)"
        :remove="() => remove('banner')"
      />
      <p class="text-xs text-ink-mute">{{ tt('JPEG, PNG ou WebP, até 5 MB. A imagem é recortada e otimizada automaticamente.') }}</p>
    </div>

    <form id="dados" class="card mt-6 scroll-mt-20 space-y-4 p-6" @submit.prevent="saveProfile">
      <h2 class="text-lg font-bold">{{ tt('Dados pessoais') }}</h2>
      <ErrorMessage v-if="profileError" :message="profileError" />
      <p v-if="profileMsg" role="status" class="rounded-xl bg-brand-soft px-3 py-2 text-sm font-medium text-heading">{{ profileMsg }}</p>
      <div>
        <label class="label" for="p-name">{{ tt('Nome') }}</label>
        <input id="p-name" v-model="profile.name" class="input" minlength="3" maxlength="60" required />
      </div>
      <div>
        <p class="label">{{ tt('E-mail') }}</p>
        <p class="text-sm text-ink-soft">{{ auth.user.email }} <span class="text-ink-mute">{{ tt('(para trocar, use o cartão abaixo)') }}</span></p>
      </div>
      <div>
        <label class="label" for="p-birth">{{ tt('Data de nascimento') }}</label>
        <input id="p-birth" v-model="profile.birthDate" class="input sm:max-w-56" type="date" :max="maxBirth" />
      </div>
      <button class="btn-primary" :disabled="profileBusy">{{ profileBusy ? tt('Salvando…') : tt('Salvar dados') }}</button>
    </form>

    <form id="email" class="card mt-6 scroll-mt-20 space-y-4 p-6" @submit.prevent="requestEmailChange">
      <h2 class="text-lg font-bold">{{ tt('Alterar e-mail') }}</h2>
      <ErrorMessage v-if="mailError" :message="mailError" />
      <p v-if="mailMsg" role="status" class="rounded-xl bg-brand-soft px-3 py-2 text-sm font-medium text-heading">{{ mailMsg }}</p>
      <div class="grid gap-4 sm:grid-cols-2">
        <div>
          <label class="label" for="m-new">{{ tt('Novo e-mail') }}</label>
          <input id="m-new" v-model="mail.next" class="input" type="email" autocomplete="email" required />
        </div>
        <div>
          <label class="label" for="m-pw">{{ tt('Sua senha') }}</label>
          <input id="m-pw" v-model="mail.password" class="input" type="password" autocomplete="current-password" required />
        </div>
      </div>
      <p class="text-xs text-ink-mute">{{ tt('Enviamos um link para o endereço novo. O e-mail só muda depois que você abrir esse link.') }}</p>
      <button class="btn-primary" :disabled="mailBusy">{{ mailBusy ? tt('Enviando…') : tt('Enviar link de confirmação') }}</button>
    </form>

    <form id="senha" class="card mt-6 scroll-mt-20 space-y-4 p-6" @submit.prevent="savePassword">
      <h2 class="text-lg font-bold">{{ tt('Alterar senha') }}</h2>
      <ErrorMessage v-if="pwError" :message="pwError" />
      <p v-if="pwMsg" role="status" class="rounded-xl bg-brand-soft px-3 py-2 text-sm font-medium text-heading">{{ pwMsg }}</p>
      <div>
        <label class="label" for="pw-current">{{ tt('Senha atual') }}</label>
        <input id="pw-current" v-model="pw.current" class="input" type="password" autocomplete="current-password" required />
      </div>
      <div class="grid gap-4 sm:grid-cols-2">
        <div>
          <label class="label" for="pw-new">{{ tt('Nova senha') }}</label>
          <input id="pw-new" v-model="pw.next" class="input" type="password" autocomplete="new-password" minlength="8" maxlength="128" required />
        </div>
        <div>
          <label class="label" for="pw-confirm">{{ tt('Confirmar nova senha') }}</label>
          <input id="pw-confirm" v-model="pw.confirm" class="input" type="password" autocomplete="new-password" minlength="8" maxlength="128" required />
        </div>
      </div>
      <p class="text-xs text-ink-mute">{{ tt('Mínimo de 8 caracteres, sem ser uma senha comum nem parecida com seu e-mail. Ao trocar, todas as sessões são encerradas.') }}</p>
      <button class="btn-primary" :disabled="pwBusy">{{ pwBusy ? tt('Salvando…') : tt('Alterar senha') }}</button>
    </form>

    <section id="privacidade" class="card mt-6 scroll-mt-20 space-y-4 p-6">
      <h2 class="text-lg font-bold">{{ tt('Seus dados e privacidade') }}</h2>
      <p class="text-sm text-ink-soft">
        {{ tt('Você pode baixar uma cópia dos seus dados ou excluir a conta. Veja a') }}
        <RouterLink :to="{ name: 'privacy' }" class="font-semibold text-heading underline">{{ tt('Política de privacidade') }}</RouterLink>.
      </p>
      <ErrorMessage v-if="lgpdError" :message="lgpdError" />
      <button type="button" class="btn-secondary" :disabled="lgpdBusy" @click="downloadData">{{ tt('Baixar meus dados (JSON)') }}</button>
      <form class="space-y-3 border-t border-line pt-4" @submit.prevent="deleteAccount">
        <label class="label" for="del-pw">{{ tt('Para excluir a conta, confirme sua senha') }}</label>
        <input id="del-pw" v-model="deletePassword" class="input sm:max-w-sm" type="password" autocomplete="current-password" required />
        <div><button class="btn-danger" :disabled="lgpdBusy">{{ tt('Excluir minha conta') }}</button></div>
      </form>
    </section>
    </template>
  </section>
</template>
