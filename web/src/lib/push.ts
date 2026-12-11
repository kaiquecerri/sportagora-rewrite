import { tt } from '@/lib/i18n'
import { api } from '@/api'

/** O navegador entrega a chave pública em base64url; a API de push quer bytes. */
export function urlBase64ToUint8Array(value: string): Uint8Array<ArrayBuffer> {
  const padded = (value + '='.repeat((4 - (value.length % 4)) % 4)).replace(/-/g, '+').replace(/_/g, '/')
  const raw = atob(padded)
  const out = new Uint8Array(new ArrayBuffer(raw.length))
  for (let i = 0; i < raw.length; i++) out[i] = raw.charCodeAt(i)
  return out
}

export const pushSupported = () => 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window

async function registration() {
  return navigator.serviceWorker.register('/sw.js')
}

export async function isPushOn(): Promise<boolean> {
  if (!pushSupported()) return false
  const reg = await navigator.serviceWorker.getRegistration('/sw.js')
  return !!(await reg?.pushManager.getSubscription())
}

/** Pede permissão, inscreve o aparelho e avisa a API. Lança Error com mensagem pronta para a tela. */
export async function enablePush(): Promise<void> {
  if (!pushSupported()) throw new Error(tt('Este navegador não suporta notificações push.'))
  const { public_key } = await api.pushConfig()
  if ((await Notification.requestPermission()) !== 'granted') throw new Error(tt('Permissão negada no navegador.'))
  const reg = await registration()
  await navigator.serviceWorker.ready
  const sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: urlBase64ToUint8Array(public_key) })
  const json = sub.toJSON()
  await api.pushSubscribe({ endpoint: sub.endpoint, keys: { p256dh: json.keys!.p256dh!, auth: json.keys!.auth! } })
}

export async function disablePush(): Promise<void> {
  const reg = await navigator.serviceWorker.getRegistration('/sw.js')
  const sub = await reg?.pushManager.getSubscription()
  if (!sub) return
  await api.pushUnsubscribe(sub.endpoint).catch(() => undefined)
  await sub.unsubscribe()
}
