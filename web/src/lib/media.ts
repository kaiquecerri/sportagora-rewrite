import avatarPadrao from '@/assets/avatar-padrao.png'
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
  if (!ACCEPTED_TYPES.includes(file.type)) return 'Envie uma imagem JPEG, PNG ou WebP.'
  if (file.size > MAX_UPLOAD_MB * 1024 * 1024) return `A imagem passa do limite de ${MAX_UPLOAD_MB} MB.`
  return null
}
