import { tt } from '@/lib/i18n'
import avatarPadrao from '@/assets/avatar-padrao.svg'
import type { Sport } from '@/api'

export const MAX_UPLOAD_MB = 5
export const ACCEPTED_TYPES = ['image/jpeg', 'image/png', 'image/webp']

export function avatarSrc(icon: string | null | undefined): string {
  return icon || avatarPadrao
}

// Silhuetas do projeto original, usadas enquanto o esporte não tem ícone próprio.
const DEFAULT_SPORT_ICONS: Record<string, string> = {
  futebol: 'futebol',
  futsal: 'futebol',
  volei: 'volei',
  basquete: 'basquete',
  handebol: 'handebol',
  natacao: 'natacao',
  corrida: 'corrida',
  ciclismo: 'ciclismo',
  skate: 'skate',
  tenis: 'tenis',
}

// Cores de cada esporte para a capa padrão (gradiente de ~135°).
const SPORT_COLORS: Record<string, [string, string]> = {
  futebol: ['#15803d', '#4ade80'],
  futsal: ['#047857', '#34d399'],
  volei: ['#b45309', '#fbbf24'],
  basquete: ['#c2410c', '#fb923c'],
  handebol: ['#1d4ed8', '#60a5fa'],
  natacao: ['#0e7490', '#22d3ee'],
  corrida: ['#be123c', '#fb7185'],
  ciclismo: ['#0f766e', '#2dd4bf'],
  skate: ['#6d28d9', '#a78bfa'],
  tenis: ['#4d7c0f', '#a3e635'],
}

/** Fundo da capa padrão do esporte (a cor da marca quando o esporte não tem cor própria). */
export function sportGradient(name: string): string {
  const [from, to] = SPORT_COLORS[slug(name)] ?? ['#A31C29', '#F0545E']
  return `linear-gradient(135deg, ${from}, ${to})`
}

function slug(name: string): string {
  return name.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()
}

/** Ícone enviado pelo admin, senão a silhueta padrão do esporte, senão nada. */
export function sportIconSrc(sport: Pick<Sport, 'name' | 'icon'>): string | null {
  if (sport.icon) return sport.icon
  const file = DEFAULT_SPORT_ICONS[slug(sport.name)]
  return file ? `/sports/${file}.svg` : null
}

/** Valida no navegador antes de enviar (a API valida de novo: isto só poupa uma ida ao servidor). */
export function validateImageFile(file: File): string | null {
  if (!ACCEPTED_TYPES.includes(file.type)) return tt('Envie uma imagem JPEG, PNG ou WebP.')
  if (file.size > MAX_UPLOAD_MB * 1024 * 1024) return tt('A imagem passa do limite de {n} MB.', { n: MAX_UPLOAD_MB })
  return null
}
