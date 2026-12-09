const dateTime = new Intl.DateTimeFormat('pt-BR', {
  weekday: 'short',
  day: '2-digit',
  month: 'short',
  hour: '2-digit',
  minute: '2-digit',
})

const brl = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' })

export function formatDateTime(iso: string): string {
  return dateTime.format(new Date(iso))
}

/** A API devolve valores monetários como string decimal ("25.50"). */
export function formatMoney(value: string | number): string {
  const n = Number(value)
  return n === 0 ? 'Grátis' : brl.format(n)
}

/** Valor de <input type="datetime-local"> ("2026-12-20T19:00") para ISO com fuso. */
export function localInputToIso(value: string): string {
  return new Date(value).toISOString()
}

export function hasStarted(iso: string, now: Date = new Date()): boolean {
  return new Date(iso).getTime() <= now.getTime()
}
