import { beforeEach, describe, expect, it } from 'vitest'
import { detectLocale, locale, setLocale, t } from './i18n'

beforeEach(() => {
  localStorage.clear()
  setLocale('pt')
})

describe('i18n', () => {
  it('traduz e troca de idioma', () => {
    expect(t('nav.login')).toBe('Entrar')
    setLocale('en')
    expect(t('nav.login')).toBe('Log in')
    setLocale('es')
    expect(t('nav.logout')).toBe('Salir')
    expect(document.documentElement.lang).toBe('es')
  })

  it('lembra a escolha', () => {
    setLocale('en')
    expect(localStorage.getItem('sa_locale')).toBe('en')
    expect(detectLocale()).toBe('en')
    expect(locale.value).toBe('en')
  })

  it('ignora valor salvo inválido', () => {
    localStorage.setItem('sa_locale', 'xx')
    expect(['pt', 'en', 'es']).toContain(detectLocale())
  })
})
