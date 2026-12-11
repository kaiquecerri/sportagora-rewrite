// Fila de check-ins feitos sem internet: o código lido fica guardado no aparelho
// e é enviado quando a conexão volta. Quem decide se vale é sempre o servidor.
const key = (eventId: number) => `sa_checkin_queue_${eventId}`

export function loadQueue(eventId: number): string[] {
  try {
    const raw = JSON.parse(localStorage.getItem(key(eventId)) ?? '[]')
    return Array.isArray(raw) ? raw.filter((c): c is string => typeof c === 'string') : []
  } catch {
    return []
  }
}

function save(eventId: number, codes: string[]) {
  if (codes.length) localStorage.setItem(key(eventId), JSON.stringify(codes))
  else localStorage.removeItem(key(eventId))
}

/** Guarda o código (sem repetir). Devolve o tamanho da fila. */
export function enqueue(eventId: number, code: string): number {
  const codes = loadQueue(eventId)
  if (!codes.includes(code)) codes.push(code)
  save(eventId, codes)
  return codes.length
}

export interface FlushResult {
  sent: number
  rejected: { code: string; message: string }[]
  /** códigos que continuam na fila porque a conexão caiu de novo */
  pending: number
}

/**
 * Envia a fila em ordem. `send` deve lançar um erro com `status === 0` quando a rede cair
 * (a fila para ali e mantém o resto); qualquer outro erro é uma recusa definitiva do servidor.
 */
export async function flush(eventId: number, send: (code: string) => Promise<unknown>): Promise<FlushResult> {
  const codes = loadQueue(eventId)
  const result: FlushResult = { sent: 0, rejected: [], pending: 0 }
  let i = 0
  for (; i < codes.length; i++) {
    const code = codes[i]!
    try {
      await send(code)
      result.sent++
    } catch (e) {
      if ((e as { status?: number }).status === 0) break
      result.rejected.push({ code, message: e instanceof Error ? e.message : 'Recusado' })
    }
  }
  const rest = codes.slice(i)
  save(eventId, rest)
  result.pending = rest.length
  return result
}
