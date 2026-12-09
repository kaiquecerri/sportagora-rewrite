import { afterEach, describe, expect, it, vi } from 'vitest'
import { formatCep, lookupCep, onlyCepDigits } from '@/lib/cep'

afterEach(() => vi.unstubAllGlobals())

function mockFetch(body: unknown, ok = true) {
  const fn = vi.fn().mockResolvedValue({ ok, json: () => Promise.resolve(body) })
  vi.stubGlobal('fetch', fn)
  return fn
}

describe('cep', () => {
  it('formata e limpa', () => {
    expect(formatCep('06400000')).toBe('06400-000')
    expect(formatCep('064')).toBe('064')
    expect(onlyCepDigits('06400-000abc99')).toBe('06400000')
  })
  it('mapeia a resposta do ViaCEP', async () => {
    const fn = mockFetch({ logradouro: 'Rua A', bairro: 'Centro', localidade: 'Barueri', uf: 'SP' })
    expect(await lookupCep('06400-000')).toEqual({ street: 'Rua A', district: 'Centro', city: 'Barueri', uf: 'SP' })
    expect(fn.mock.calls[0]![0]).toBe('https://viacep.com.br/ws/06400000/json/')
  })
  it('CEP inexistente devolve null; CEP incompleto nem consulta', async () => {
    mockFetch({ erro: true })
    expect(await lookupCep('99999999')).toBeNull()
    const fn = mockFetch({})
    expect(await lookupCep('123')).toBeNull()
    expect(fn).not.toHaveBeenCalled()
  })
  it('lança erro se o serviço falhar', async () => {
    mockFetch({}, false)
    await expect(lookupCep('06400000')).rejects.toThrow()
  })
})
