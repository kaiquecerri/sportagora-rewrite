// Tradução leve (sem biblioteca): português é o padrão e a referência.
// Texto sem tradução cai no português, então dá para traduzir a tela aos poucos.
import { ref } from 'vue'

export type Locale = 'pt' | 'en' | 'es'
export const LOCALES: { code: Locale; label: string }[] = [
  { code: 'pt', label: 'Português' },
  { code: 'en', label: 'English' },
  { code: 'es', label: 'Español' },
]

const pt = {
  'nav.practice': 'Pratique',
  'nav.plans': 'Planos',
  'nav.events': 'Eventos',
  'nav.create_event': 'Criar evento',
  'nav.profile': 'Meu perfil',
  'nav.tickets': 'Meus ingressos',
  'nav.favorites': 'Favoritos',
  'nav.my_events': 'Meus eventos',
  'nav.organizer_panel': 'Painel do organizador',
  'nav.become_organizer': 'Seja organizador',
  'nav.admin': 'Painel admin',
  'nav.logout': 'Sair',
  'nav.login': 'Entrar',
  'nav.register': 'Criar conta',
  'nav.signup': 'Cadastre-se',
  'nav.search_placeholder': 'Buscar eventos…',
  'nav.search_label': 'Buscar eventos',
  'nav.language': 'Idioma',
  'nav.dark_mode': 'Modo escuro',
  'footer.join': 'Participe',
  'footer.explore': 'Explore',
  'footer.tagline': 'Encontre e organize eventos esportivos perto de você: partidas, corridas e treinos, com ingresso na hora.',
  'footer.terms': 'Termos',
  'footer.privacy': 'Privacidade',
  'footer.top': 'Voltar ao topo',
} as const

export type MessageKey = keyof typeof pt
type Dict = Record<MessageKey, string>

const en: Dict = {
  'nav.practice': 'Practice',
  'nav.plans': 'Plans',
  'nav.events': 'Events',
  'nav.create_event': 'Create event',
  'nav.profile': 'My profile',
  'nav.tickets': 'My tickets',
  'nav.favorites': 'Favorites',
  'nav.my_events': 'My events',
  'nav.organizer_panel': 'Organizer dashboard',
  'nav.become_organizer': 'Become an organizer',
  'nav.admin': 'Admin panel',
  'nav.logout': 'Log out',
  'nav.login': 'Log in',
  'nav.register': 'Sign up',
  'nav.signup': 'Sign up',
  'nav.search_placeholder': 'Search events…',
  'nav.search_label': 'Search events',
  'nav.language': 'Language',
  'nav.dark_mode': 'Dark mode',
  'footer.join': 'Join',
  'footer.explore': 'Explore',
  'footer.tagline': 'Find and organize sports events near you: matches, races and workouts, with instant tickets.',
  'footer.terms': 'Terms',
  'footer.privacy': 'Privacy',
  'footer.top': 'Back to top',
}

const es: Dict = {
  'nav.practice': 'Practica',
  'nav.plans': 'Planes',
  'nav.events': 'Eventos',
  'nav.create_event': 'Crear evento',
  'nav.profile': 'Mi perfil',
  'nav.tickets': 'Mis entradas',
  'nav.favorites': 'Favoritos',
  'nav.my_events': 'Mis eventos',
  'nav.organizer_panel': 'Panel del organizador',
  'nav.become_organizer': 'Sé organizador',
  'nav.admin': 'Panel de administración',
  'nav.logout': 'Salir',
  'nav.login': 'Entrar',
  'nav.register': 'Crear cuenta',
  'nav.signup': 'Regístrate',
  'nav.search_placeholder': 'Buscar eventos…',
  'nav.search_label': 'Buscar eventos',
  'nav.language': 'Idioma',
  'nav.dark_mode': 'Modo oscuro',
  'footer.join': 'Participa',
  'footer.explore': 'Explora',
  'footer.tagline': 'Encuentra y organiza eventos deportivos cerca de ti: partidos, carreras y entrenamientos, con entrada al instante.',
  'footer.terms': 'Términos',
  'footer.privacy': 'Privacidad',
  'footer.top': 'Volver arriba',
}

const dictionaries: Record<Locale, Partial<Dict>> = { pt, en, es }
const STORAGE_KEY = 'sa_locale'

function isLocale(v: unknown): v is Locale {
  return v === 'pt' || v === 'en' || v === 'es'
}

/** Idioma salvo; senão o do navegador (en/es); senão português. */
export function detectLocale(): Locale {
  const saved = localStorage.getItem(STORAGE_KEY)
  if (isLocale(saved)) return saved
  const lang = (navigator.language || 'pt').slice(0, 2).toLowerCase()
  return isLocale(lang) ? lang : 'pt'
}

export const locale = ref<Locale>(detectLocale())
document.documentElement.lang = { pt: 'pt-BR', en: 'en', es: 'es' }[locale.value]

export function setLocale(next: Locale) {
  locale.value = next
  localStorage.setItem(STORAGE_KEY, next)
  document.documentElement.lang = { pt: 'pt-BR', en: 'en', es: 'es' }[next]
}

export function t(key: MessageKey): string {
  return dictionaries[locale.value][key] ?? pt[key]
}
