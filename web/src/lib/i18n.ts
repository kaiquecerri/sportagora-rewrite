// Tradução leve (sem biblioteca): português é o padrão e a referência.
// Texto sem tradução cai no português, então dá para traduzir a tela aos poucos.
import { ref, watch } from 'vue'
import { textEn, textEs } from './i18n.text'
import { moreEn, moreEs } from './i18n.text.more'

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
  'common.prev': 'Anterior',
  'common.next': 'Próxima',
  'pager.aria': 'Paginação',
  'pager.status': 'Página {p} de {n} · {total} no total',
  'home.hero_title': 'Eventos esportivos perto de você',
  'home.hero_sub': 'Encontre uma partida, corrida ou treino e garanta sua vaga.',
  'home.choose_sport': 'Escolha seu esporte',
  'home.all': 'Todos',
  'home.search': 'Buscar',
  'home.event_name': 'Nome do evento',
  'home.city': 'Cidade',
  'home.state': 'UF',
  'home.clear': 'Limpar filtros',
  'home.save_search': 'Avisar-me de novos eventos com esta busca',
  'home.upcoming': 'Próximos eventos',
  'home.event_one': 'evento',
  'home.event_many': 'eventos',
  'home.none': 'Nenhum evento encontrado',
  'home.try_other': 'Tente outro esporte ou cidade.',
  'card.from': 'a partir de ',
  'card.free': 'Grátis',
  'auth.welcome_back': 'Bem-vindo de volta!',
  'auth.no_account': 'Ainda não possuo uma conta',
  'auth.email': 'E-mail',
  'auth.password': 'Senha',
  'auth.show': 'Mostrar',
  'auth.hide': 'Ocultar',
  'auth.forgot': 'Esqueci minha senha',
  'auth.connect': 'Conectar-se',
  'auth.connecting': 'Conectando…',
  'auth.resend': 'Reenviar e-mail de confirmação',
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
  'common.prev': 'Previous',
  'common.next': 'Next',
  'pager.aria': 'Pagination',
  'pager.status': 'Page {p} of {n} · {total} total',
  'home.hero_title': 'Sports events near you',
  'home.hero_sub': 'Find a match, race or workout and book your spot.',
  'home.choose_sport': 'Choose your sport',
  'home.all': 'All',
  'home.search': 'Search',
  'home.event_name': 'Event name',
  'home.city': 'City',
  'home.state': 'State',
  'home.clear': 'Clear filters',
  'home.save_search': 'Notify me about new events for this search',
  'home.upcoming': 'Upcoming events',
  'home.event_one': 'event',
  'home.event_many': 'events',
  'home.none': 'No events found',
  'home.try_other': 'Try another sport or city.',
  'card.from': 'from ',
  'card.free': 'Free',
  'auth.welcome_back': 'Welcome back!',
  'auth.no_account': 'I don\'t have an account yet',
  'auth.email': 'Email',
  'auth.password': 'Password',
  'auth.show': 'Show',
  'auth.hide': 'Hide',
  'auth.forgot': 'Forgot my password',
  'auth.connect': 'Log in',
  'auth.connecting': 'Signing in…',
  'auth.resend': 'Resend confirmation email',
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
  'common.prev': 'Anterior',
  'common.next': 'Siguiente',
  'pager.aria': 'Paginación',
  'pager.status': 'Página {p} de {n} · {total} en total',
  'home.hero_title': 'Eventos deportivos cerca de ti',
  'home.hero_sub': 'Encuentra un partido, carrera o entrenamiento y reserva tu lugar.',
  'home.choose_sport': 'Elige tu deporte',
  'home.all': 'Todos',
  'home.search': 'Buscar',
  'home.event_name': 'Nombre del evento',
  'home.city': 'Ciudad',
  'home.state': 'Estado',
  'home.clear': 'Limpiar filtros',
  'home.save_search': 'Avisarme de nuevos eventos con esta búsqueda',
  'home.upcoming': 'Próximos eventos',
  'home.event_one': 'evento',
  'home.event_many': 'eventos',
  'home.none': 'No se encontraron eventos',
  'home.try_other': 'Prueba con otro deporte o ciudad.',
  'card.from': 'desde ',
  'card.free': 'Gratis',
  'auth.welcome_back': '¡Bienvenido de nuevo!',
  'auth.no_account': 'Aún no tengo cuenta',
  'auth.email': 'Correo electrónico',
  'auth.password': 'Contraseña',
  'auth.show': 'Mostrar',
  'auth.hide': 'Ocultar',
  'auth.forgot': 'Olvidé mi contraseña',
  'auth.connect': 'Conectarse',
  'auth.connecting': 'Conectando…',
  'auth.resend': 'Reenviar correo de confirmación',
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

/** Traduz a chave; `{nome}` no texto é trocado pelo valor em `params`. */
export function t(key: MessageKey, params?: Record<string, string | number | null | undefined>): string {
  const text: string = dictionaries[locale.value][key] ?? pt[key]
  return params ? text.replace(/\{(\w+)\}/g, (m, k: string) => String(params[k] ?? m)) : text
}

const dictEn: Record<string, string> = { ...textEn, ...moreEn }
const dictEs: Record<string, string> = { ...textEs, ...moreEs }

type Params = Record<string, string | number | null | undefined>

function fill(text: string, params: Params): string {
  return text.replace(/\{(\w+)\}/g, (m, k: string) => (k in params ? String(params[k] ?? '') : m))
}

// Frases com {x} que chegam prontas do servidor (ex.: "Limite de 5 fotos por pessoa") casam por padrão.
type Pattern = { re: RegExp; names: string[]; out: string }
const patterns: Partial<Record<Locale, Pattern[]>> = {}
function patternsFor(loc: 'en' | 'es'): Pattern[] {
  return (patterns[loc] ??= Object.entries(loc === 'en' ? dictEn : dictEs)
    .filter(([k]) => /\{\w+\}/.test(k))
    .sort((a, b) => b[0].replace(/\{\w+\}/g, '').length - a[0].replace(/\{\w+\}/g, '').length) // o mais específico primeiro
    .map(([k, out]) => {
      const names: string[] = []
      const src = k
        .replace(/[.*+?^$()|[\]\\]/g, (c) => '\\' + c)
        .replace(/\{(\w+)\}/g, (_m, n: string) => {
          names.push(n)
          return '(.+?)'
        })
      return { re: new RegExp('^' + src + '$'), names, out }
    }))
}

/** Traduz uma frase pelo próprio texto em português (ver i18n.text*.ts). Aceita {param}. Sem tradução, devolve o original. */
export function tt(text: string, params?: Params): string {
  if (locale.value === 'pt') return params ? fill(text, params) : text
  const loc = locale.value
  const hit = (loc === 'en' ? dictEn : dictEs)[text]
  if (hit !== undefined) return params ? fill(hit, params) : hit
  if (!params) {
    for (const p of patternsFor(loc)) {
      const m = p.re.exec(text)
      if (m) return fill(p.out, Object.fromEntries(p.names.map((n, i) => [n, m[i + 1]])))
    }
  }
  return params ? fill(text, params) : text
}

// Título da aba e descrição da página acompanham o idioma (o texto original do index.html é a chave).
const baseTitle = document.title
const descTag = document.querySelector<HTMLMetaElement>('meta[name="description"]')
const baseDesc = descTag?.content ?? ''
function applyHead() {
  document.title = tt(baseTitle)
  if (descTag && baseDesc) descTag.content = tt(baseDesc)
}
applyHead()
watch(locale, applyHead)
