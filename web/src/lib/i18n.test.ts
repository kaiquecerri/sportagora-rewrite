import { beforeEach, describe, expect, it } from 'vitest'
import { detectLocale, locale, setLocale, t, tt } from './i18n'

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

describe('tt (tradução por frase)', () => {
  it('mantém o português e troca {param}', () => {
    setLocale('pt')
    expect(tt('Cancelar')).toBe('Cancelar')
    expect(tt('{n} evento(s)', { n: 3 })).toBe('3 evento(s)')
  })

  it('traduz frase exata e com parâmetros em inglês e espanhol', () => {
    setLocale('en')
    expect(tt('Cancelar')).toBe('Cancel')
    expect(tt('{n} evento(s)', { n: 2 })).toBe('2 event(s)')
    setLocale('es')
    expect(tt('Cancelar')).toBe('Cancelar')
    expect(tt('Sair')).toBe('Salir')
    setLocale('pt')
  })

  it('traduz mensagens do servidor que chegam com valores já preenchidos', () => {
    setLocale('en')
    expect(tt('Limite de 5 fotos por pessoa')).toBe('Limit of 5 photos per person')
    expect(tt('Muitas tentativas. Tente novamente em 7 min.')).toBe('Too many attempts. Try again in 7 min.')
    expect(tt('Frase que ninguém traduziu')).toBe('Frase que ninguém traduziu')
    setLocale('pt')
  })
})
