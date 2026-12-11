import { describe, expect, it } from 'vitest'
import { formatMoney, hasStarted, localInputToIso } from '@/lib/format'
import { setLocale } from '@/lib/i18n'

setLocale('pt')

describe('formatMoney', () => {
  it('mostra Grátis para zero (string ou número)', () => {
    expect(formatMoney('0.00')).toBe('Grátis')
    expect(formatMoney(0)).toBe('Grátis')
  })

  it('formata em reais', () => {
    expect(formatMoney('25.50').replace(/\s/g, ' ')).toBe('R$ 25,50')
  })
})

describe('localInputToIso', () => {
  it('converte datetime-local em ISO com fuso (UTC)', () => {
    expect(localInputToIso('2030-01-01T10:00')).toMatch(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:00\.000Z$/)
  })
})

describe('hasStarted', () => {
  const now = new Date('2030-06-01T12:00:00Z')
  it('compara com o instante dado', () => {
    expect(hasStarted('2030-06-01T11:59:59Z', now)).toBe(true)
    expect(hasStarted('2030-06-01T12:00:00Z', now)).toBe(true)
    expect(hasStarted('2030-06-01T12:00:01Z', now)).toBe(false)
  })
})
