import { beforeEach, describe, expect, it, vi } from 'vitest'
import { applyTheme, initialTheme, saveTheme, THEME_KEY } from '@/lib/theme'

function mockSystem(dark: boolean) {
  vi.stubGlobal('matchMedia', () => ({ matches: dark }))
}

beforeEach(() => {
  localStorage.clear()
  document.documentElement.className = ''
})

describe('tema', () => {
  it('sem escolha salva, segue o sistema', () => {
    mockSystem(true)
    expect(initialTheme()).toBe('dark')
    mockSystem(false)
    expect(initialTheme()).toBe('light')
  })
  it('a escolha salva vale mais que o sistema', () => {
    mockSystem(true)
    localStorage.setItem(THEME_KEY, 'light')
    expect(initialTheme()).toBe('light')
  })
  it('ignora valor salvo inválido', () => {
    mockSystem(false)
    localStorage.setItem(THEME_KEY, 'roxo')
    expect(initialTheme()).toBe('light')
  })
  it('aplica a classe dark e salva', () => {
    saveTheme('dark')
    expect(document.documentElement.classList.contains('dark')).toBe(true)
    expect(localStorage.getItem(THEME_KEY)).toBe('dark')
    applyTheme('light')
    expect(document.documentElement.classList.contains('dark')).toBe(false)
  })
})
