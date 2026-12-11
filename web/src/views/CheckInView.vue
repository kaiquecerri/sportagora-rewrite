<script setup lang="ts">
import Pager from '@/components/Pager.vue'
import { usePaged } from '@/lib/paged'
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { api, type Attendee } from '@/api'
import ErrorMessage from '@/components/ErrorMessage.vue'
import { confirmDialog } from '@/lib/confirm'
import { formatDateTime } from '@/lib/format'
import { enqueue, flush, loadQueue } from '@/lib/offlineQueue'

const props = defineProps<{ id: number }>()

// ---------- sem internet: guarda o código e envia quando a conexão voltar ----------
const queued = ref(loadQueue(props.id).length)
const syncMsg = ref('')

async function syncQueue() {
  if (!queued.value) return
  const r = await flush(props.id, (c) => api.checkIn(props.id, c))
  queued.value = r.pending
  const parts = [`${r.sent} liberado(s)`]
  if (r.rejected.length) parts.push(`${r.rejected.length} recusado(s): ${r.rejected.map((x) => x.message).join('; ')}`)
  if (r.pending) parts.push(`${r.pending} ainda aguardando conexão`)
  syncMsg.value = parts.join(' · ')
  await loadAttendees()
}

const attendees = ref<Attendee[]>([])
const { visible: attendeesPage, offset: pageOffset, total: pageTotal, go: goPage } = usePaged(attendees, 20)
const code = ref('')
const busy = ref(false)
const error = ref('')
const ok = ref('')
const loadError = ref('')

const used = computed(() => attendees.value.filter((a) => a.used_at).length)

async function loadAttendees() {
  try {
    attendees.value = await api.attendees(props.id)
  } catch (e) {
    loadError.value = e instanceof Error ? e.message : 'Não foi possível carregar os inscritos'
  }
}

async function validate(value: string) {
  const trimmed = value.trim()
  if (!trimmed || busy.value) return
  busy.value = true
  error.value = ''
  ok.value = ''
  try {
    const r = await api.checkIn(props.id, trimmed)
    ok.value = `Entrada liberada: ${r.attendee_name} (${r.ticket_name})`
    code.value = ''
    await loadAttendees()
  } catch (e) {
    if ((e as { status?: number }).status === 0) {
      queued.value = enqueue(props.id, trimmed)
      ok.value = `Sem conexão: código guardado (${queued.value} na fila). Será enviado quando a internet voltar.`
      code.value = ''
    } else {
      error.value = e instanceof Error ? e.message : 'Não foi possível validar'
    }
  } finally {
    busy.value = false
  }
}

async function refund(a: Attendee) {
  const okay = await confirmDialog({
    title: 'Estornar ingresso',
    message: `Cancelar a inscrição de ${a.name} e devolver o valor pago?`,
    confirmText: 'Estornar',
    danger: true,
  })
  if (!okay) return
  error.value = ''
  try {
    await api.refundRegistration(a.registration_id)
    await loadAttendees()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Não foi possível estornar'
  }
}

// ---------- leitura pela câmera (só nos navegadores que têm BarcodeDetector) ----------
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const Detector = (window as any).BarcodeDetector as (new (o: { formats: string[] }) => { detect(v: HTMLVideoElement): Promise<{ rawValue: string }[]> }) | undefined
const canScan = !!Detector && !!navigator.mediaDevices?.getUserMedia
const scanning = ref(false)
const video = ref<HTMLVideoElement | null>(null)
let stream: MediaStream | null = null
let timer: number | undefined
// depois de ler um QR a câmera pausa: senão ela lê o mesmo código de novo e o resultado vira "ingresso já utilizado"
const SCAN_PAUSE_MS = 3000
const pausedUntil = ref(0)

async function startScan() {
  if (!Detector) return
  error.value = ''
  try {
    stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } })
  } catch {
    error.value = 'Não foi possível acessar a câmera. Digite o código manualmente.'
    return
  }
  scanning.value = true
  await new Promise((r) => setTimeout(r, 0))
  if (!video.value) return
  video.value.srcObject = stream
  await video.value.play()
  const detector = new Detector({ formats: ['qr_code'] })
  timer = window.setInterval(async () => {
    if (!video.value || busy.value || Date.now() < pausedUntil.value) return
    const found = await detector.detect(video.value).catch(() => [])
    const first = found[0]
    if (!first) return
    pausedUntil.value = Date.now() + SCAN_PAUSE_MS
    await validate(first.rawValue)
    pausedUntil.value = Date.now() + SCAN_PAUSE_MS // a pausa conta a partir da resposta, não da leitura
  }, 600)
}

function stopScan() {
  window.clearInterval(timer)
  stream?.getTracks().forEach((t) => t.stop())
  stream = null
  scanning.value = false
}

onMounted(() => {
  void loadAttendees()
  window.addEventListener('online', syncQueue)
  void syncQueue()
})
onBeforeUnmount(() => {
  stopScan()
  window.removeEventListener('online', syncQueue)
})
</script>

<template>
  <section class="mx-auto max-w-3xl">
    <RouterLink :to="{ name: 'my-events' }" class="text-sm text-heading hover:underline">← Meus eventos</RouterLink>
    <h1 class="mt-2 text-2xl font-extrabold text-heading">Portaria</h1>
    <p class="text-sm text-ink-soft">Leia o QR code do ingresso ou digite o código para liberar a entrada.</p>

    <div class="card mt-6 space-y-4 p-6">
      <ErrorMessage v-if="error" :message="error" />
      <p v-if="ok" role="status" class="rounded-2xl bg-emerald-600 px-4 py-4 text-center text-lg font-extrabold text-white shadow">✓ {{ ok }}</p>

      <div v-if="queued" class="flex flex-wrap items-center gap-3 rounded-2xl bg-sunken px-4 py-3 text-sm">
        <span>{{ queued }} check-in(s) aguardando conexão.</span>
        <button type="button" class="btn-secondary" @click="syncQueue">Enviar agora</button>
      </div>
      <p v-if="syncMsg" role="status" class="text-sm text-ink-soft">{{ syncMsg }}</p>

      <form class="flex flex-wrap gap-3" @submit.prevent="validate(code)">
        <input v-model="code" class="input min-w-0 flex-1 !py-3 !text-base" placeholder="Código do ingresso" aria-label="Código do ingresso" autocomplete="off" maxlength="64" />
        <button class="btn-primary !px-8 !py-3 !text-base" :disabled="busy">{{ busy ? 'Validando…' : 'Validar' }}</button>
      </form>

      <div v-if="canScan">
        <button v-if="!scanning" type="button" class="btn-primary !py-3 !text-base" @click="startScan">📷 Ler QR code com a câmera</button>
        <div v-else class="space-y-2">
          <video ref="video" class="w-full max-w-sm rounded-xl bg-black" playsinline muted />
          <p class="text-xs text-ink-mute">Depois de cada leitura a câmera pausa por 3 segundos.</p>
          <button type="button" class="btn-secondary" @click="stopScan">Parar câmera</button>
        </div>
      </div>
    </div>

    <div class="mt-8 flex items-baseline justify-between">
      <h2 class="text-lg font-bold text-heading">Inscritos</h2>
      <p class="text-sm text-ink-soft">
        {{ used }} de {{ attendees.length }} já entraram ·
        <a :href="`/api/events/${props.id}/attendees.csv`" class="font-semibold underline" download>Exportar CSV</a>
      </p>
    </div>
    <ErrorMessage v-if="loadError" :message="loadError" class="mt-2" />
    <p v-else-if="attendees.length === 0" class="mt-3 text-ink-mute">Ninguém se inscreveu ainda.</p>
    <ul v-else class="mt-3 divide-y divide-line rounded-2xl border border-line bg-surface">
      <li v-for="a in attendeesPage" :key="a.registration_id" class="flex flex-wrap items-center justify-between gap-2 px-4 py-3">
        <div>
          <p class="font-semibold">{{ a.name }}</p>
          <p class="text-sm text-ink-mute">{{ a.ticket_name }}</p>
        </div>
        <button v-if="a.paid_at && !a.used_at" type="button" class="btn-secondary" @click="refund(a)">Estornar</button>
        <span v-if="a.used_at" class="rounded-full bg-brand-soft px-2.5 py-0.5 text-xs font-semibold text-heading">
          Entrou {{ formatDateTime(a.used_at) }}
        </span>
        <span v-else-if="a.paid_at" class="rounded-full bg-sunken px-2.5 py-0.5 text-xs font-semibold text-ink-soft">Aguardando</span>
        <span v-else class="rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-semibold text-amber-800">Pagamento pendente</span>
      </li>
    </ul>
    <Pager :total="pageTotal" :limit="20" :offset="pageOffset" @go="goPage" />
  </section>
</template>
