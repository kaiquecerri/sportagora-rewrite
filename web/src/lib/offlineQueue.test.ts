import { beforeEach, describe, expect, it } from 'vitest'
import { enqueue, flush, loadQueue } from './offlineQueue'

beforeEach(() => localStorage.clear())

describe('fila offline de check-in', () => {
  it('guarda sem repetir', () => {
    enqueue(1, 'A')
    expect(enqueue(1, 'A')).toBe(1)
    expect(enqueue(1, 'B')).toBe(2)
    expect(loadQueue(2)).toEqual([])
  })

  it('envia tudo e limpa a fila', async () => {
    enqueue(1, 'A')
    enqueue(1, 'B')
    const r = await flush(1, async () => undefined)
    expect(r).toEqual({ sent: 2, rejected: [], pending: 0 })
    expect(loadQueue(1)).toEqual([])
  })

  it('recusa definitiva sai da fila; queda de rede mantém o resto', async () => {
    enqueue(1, 'A')
    enqueue(1, 'B')
    enqueue(1, 'C')
    const r = await flush(1, async (code) => {
      if (code === 'A') throw Object.assign(new Error('já usado'), { status: 409 })
      if (code === 'B') throw Object.assign(new Error('sem rede'), { status: 0 })
    })
    expect(r.sent).toBe(0)
    expect(r.rejected).toEqual([{ code: 'A', message: 'já usado' }])
    expect(r.pending).toBe(2)
    expect(loadQueue(1)).toEqual(['B', 'C'])
  })

  it('ignora lixo no armazenamento', () => {
    localStorage.setItem('sa_checkin_queue_1', '{nao json')
    expect(loadQueue(1)).toEqual([])
    localStorage.setItem('sa_checkin_queue_1', '{"a":1}')
    expect(loadQueue(1)).toEqual([])
  })
})
