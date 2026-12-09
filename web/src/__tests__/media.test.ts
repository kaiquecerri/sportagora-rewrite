import { describe, expect, it } from 'vitest'
import { avatarSrc, sportIconSrc, validateImageFile } from '@/lib/media'

const file = (type: string, size = 10) => new File([new Uint8Array(size)], 'a', { type })

describe('validateImageFile', () => {
  it('aceita JPEG, PNG e WebP', () => {
    for (const t of ['image/jpeg', 'image/png', 'image/webp']) expect(validateImageFile(file(t))).toBeNull()
  })
  it('recusa outros tipos', () => {
    expect(validateImageFile(file('image/gif'))).toMatch(/JPEG, PNG ou WebP/)
    expect(validateImageFile(file('text/html'))).not.toBeNull()
  })
  it('recusa arquivo acima de 5 MB', () => {
    expect(validateImageFile(file('image/png', 5 * 1024 * 1024 + 1))).toMatch(/5 MB/)
    expect(validateImageFile(file('image/png', 5 * 1024 * 1024))).toBeNull()
  })
})

describe('imagens padrão', () => {
  it('usa a foto enviada ou o avatar padrão', () => {
    expect(avatarSrc('/uploads/avatars/x.webp')).toBe('/uploads/avatars/x.webp')
    expect(avatarSrc(null)).toBeTruthy()
  })
  it('ícone do esporte: enviado > silhueta padrão (sem acento) > nenhum', () => {
    expect(sportIconSrc({ name: 'Vôlei', icon: '/uploads/sports/v.webp' })).toBe('/uploads/sports/v.webp')
    expect(sportIconSrc({ name: 'Vôlei', icon: null })).toBe('/sports/volei.svg')
    expect(sportIconSrc({ name: 'Natação', icon: null })).toBe('/sports/natacao.svg')
    expect(sportIconSrc({ name: 'Tênis', icon: null })).toBe('/sports/tenis.svg')
    expect(sportIconSrc({ name: 'Sinuca', icon: null })).toBeNull()
  })
})
