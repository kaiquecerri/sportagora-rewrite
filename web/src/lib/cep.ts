import { tt } from '@/lib/i18n'
export interface CepAddress {
  street: string
  district: string
  city: string
  uf: string
}

/** Só os dígitos, no máximo 8. */
export function onlyCepDigits(value: string): string {
  return value.replace(/\D/g, '').slice(0, 8)
}

export function formatCep(value: string): string {
  const d = onlyCepDigits(value)
  return d.length > 5 ? `${d.slice(0, 5)}-${d.slice(5)}` : d
}

/**
 * Busca o endereço no ViaCEP (serviço público; só o CEP sai do navegador).
 * Devolve null se o CEP não existe e lança erro se o serviço não respondeu.
 */
export async function lookupCep(cep: string): Promise<CepAddress | null> {
  const digits = onlyCepDigits(cep)
  if (digits.length !== 8) return null
  const response = await fetch(`https://viacep.com.br/ws/${digits}/json/`)
  if (!response.ok) throw new Error(tt('Serviço de CEP indisponível'))
  const data = (await response.json()) as Record<string, string | boolean | undefined>
  if (data.erro) return null
  return {
    street: String(data.logradouro ?? ''),
    district: String(data.bairro ?? ''),
    city: String(data.localidade ?? ''),
    uf: String(data.uf ?? ''),
  }
}
