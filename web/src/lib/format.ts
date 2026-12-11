import { locale, tt } from '@/lib/i18n'

const TAGS = { pt: 'pt-BR', en: 'en-US', es: 'es-ES' } as const
const dateOptions: Intl.DateTimeFormatOptions = { weekday: 'short', day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' }
const brl = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' })

export function formatDateTime(iso: string): string {
  return new Intl.DateTimeFormat(TAGS[locale.value], dateOptions).format(new Date(iso))
}

/** A API devolve valores monetários como string decimal ("25.50"). */
export function formatMoney(value: string | number): string {
  const n = Number(value)
  return n === 0 ? tt('Grátis') : brl.format(n)
}

/** Valor de <input type="datetime-local"> ("2026-12-20T19:00") para ISO com fuso. */
export function localInputToIso(value: string): string {
  return new Date(value).toISOString()
}

/** ISO com fuso -> valor de <input type="datetime-local"> no horário local. */
export function isoToLocalInput(iso: string): string {
  const d = new Date(iso)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}

export function hasStarted(iso: string, now: Date = new Date()): boolean {
  return new Date(iso).getTime() <= now.getTime()
}
