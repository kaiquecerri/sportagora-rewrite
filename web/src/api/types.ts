export type Permission = 'comum' | 'organizador' | 'administrador'

export interface User {
  id: number
  name: string
  email: string
  permission: Permission
  birth_date: string | null
  icon: string | null
  banner: string | null
  created_at: string
}

export interface Sport {
  id: number
  name: string
  icon: string | null
  banner: string | null
}

export interface Address {
  id: number
  uf: string | null
  city: string | null
  cep: string | null
  street: string | null
  district: string | null
  house_number: string | null
  complement: string | null
  latitude: number | null
  longitude: number | null
}

export interface AddressInput {
  uf: string
  city: string
  street: string
  cep?: string
  district?: string
  house_number?: string
  complement?: string
}

export interface Organizer {
  id: number
  name: string
  following: boolean
}

export interface Badge {
  threshold: number
  name: string
  icon: string
  unlocked: boolean
}

export interface EventQuestion {
  id: number
  user_id: number
  asker_name: string
  question: string
  answer: string | null
  answered_at: string | null
  created_at: string
}

export interface ReferralInfo {
  code: string
  credits_available: string
}

export interface SavedSearch {
  id: number
  sport_id: number | null
  uf: string | null
  city: string | null
  q: string | null
  created_at: string
}

export interface EventItem {
  id: number
  user_id: number
  title: string
  description: string
  starts_at: string
  ends_at: string
  created_at: string
  updated_at: string | null
  active: boolean
  banner: string | null
  sport: Sport
  address: Address
  /** só nas listagens: menor preço e vagas restantes */
  min_price?: string | null
  spots_left?: number | null
}

export interface EventPage {
  items: EventItem[]
  total: number
  limit: number
  offset: number
}

export interface EventInput {
  sport_id: number
  title: string
  description: string
  starts_at: string
  ends_at: string
  address: AddressInput
}

export type EventUpdateInput = Partial<EventInput>

export interface Message {
  message: string
}

export interface ProfileInput {
  name?: string
  birth_date?: string
}

export interface EventFilters {
  q?: string
  sport_id?: number
  uf?: string
  city?: string
  limit?: number
  offset?: number
}

export interface TicketBatch {
  position: number
  quantity: number
  value: string
}

export interface Ticket {
  id: number
  event_id: number
  name: string
  /** Decimal serializado como string, ex.: "25.50" */
  value: string
  quantity: number
  sold: number
  available: number
  /** preço do próximo a vender; igual a `value` quando não tem lotes */
  current_price: string
  batches: TicketBatch[]
}

export interface DashboardEvent {
  event_id: number
  title: string
  starts_at: string
  capacity: number
  confirmed: number
  pending: number
  checked_in: number
  waitlist: number
  revenue: string
}

export interface Dashboard {
  events: number
  confirmed: number
  checked_in: number
  waitlist: number
  revenue: string
  per_event: DashboardEvent[]
  last_days: { day: string; count: number }[]
}

export interface ReviewItem {
  rating: number
  comment: string | null
  author: string
  created_at: string
}

export interface ReviewSummary {
  average: number | null
  count: number
  items: ReviewItem[]
}

export interface MyReview {
  can_review: boolean
  rating: number | null
  comment: string | null
}

export interface Coupon {
  id: number
  code: string
  percent: number | null
  amount_off: string | null
  max_uses: number | null
  max_uses_per_user: number | null
  used: number
  expires_at: string | null
  active: boolean
}

export interface CouponInput {
  code: string
  percent?: number | null
  amount_off?: string | null
  max_uses?: number | null
  max_uses_per_user?: number | null
  expires_at?: string | null
}

export interface CouponQuote {
  code: string
  percent: number | null
  amount_off: string | null
  original: string
  final: string
}

export type PayoutStatus = 'aguardando' | 'a_pagar' | 'quitado' | 'acerto'

export interface EventBalance {
  event_id: number
  title: string
  ends_at: string
  gross: string
  platform_fee: string
  gateway_fee: string
  fee: string
  net: string
  paid: string
  balance: string
  available_at: string
  status: PayoutStatus
}

export interface AdminBalance extends EventBalance {
  organizer_id: number
  organizer_name: string
  pix_key: string | null
}

export interface PayoutRead {
  id: number
  event_id: number
  event_title: string
  amount: string
  note: string | null
  created_at: string
}

export interface MyPayouts {
  platform_fee_percent: string
  gateway_fee_percent: string
  fee_percent: string
  hold_days: number
  pix_key: string | null
  events: EventBalance[]
  payouts: PayoutRead[]
}

export interface WaitlistEntry {
  ticket_id: number
  ticket_name: string
  event_id: number
  event_title: string
  event_starts_at: string
  /** 1 = próximo a receber a vaga */
  position: number
  /** true: a vaga abriu e está reservada para você até `claim_deadline` */
  offered: boolean
  claim_deadline: string | null
}

export interface TicketInput {
  name: string
  value: number
  quantity: number
}

export type RegistrationStatus = 'pendente' | 'pago' | 'usado'

export interface Registration {
  id: number
  ticket_id: number
  ticket_name: string
  event_id: number
  event_title: string
  event_starts_at: string
  created_at: string
  paid_at: string | null
  used_at: string | null
  price_paid: string | null
  code: string | null
  pay_until: string | null
  needs_payment: boolean
  coupon_code: string | null
  /** valor a pagar já com o cupom (só pendentes) */
  amount_due: string | null
  status: RegistrationStatus
}

export interface GroupRegistrationItem {
  email: string
  ok: boolean
  reason: string | null
  registration_id: number | null
}

export interface CheckInResult {
  attendee_name: string
  ticket_name: string
  used_at: string
}

export interface Attendee {
  registration_id: number
  name: string
  ticket_name: string
  paid_at: string | null
  used_at: string | null
}

export interface Token {
  access_token: string
  token_type: string
}

export interface SignUpInput {
  name: string
  email: string
  password: string
  birth_date: string
  accept_terms: boolean
  referral_code?: string
}

// ---------- administração ----------
export type AccountStatus = 'ativada' | 'desativada' | 'excluida'

export interface AdminUser {
  id: number
  name: string
  email: string
  permission: Permission
  status: AccountStatus
  birth_date: string | null
  icon: string | null
  email_verified_at: string | null
  created_at: string
  events_count: number
  registrations_count: number
}

export interface AdminPage<T> {
  items: T[]
  total: number
  limit: number
  offset: number
}

export interface AdminUserFilters {
  q?: string
  permission?: Permission | ''
  status?: AccountStatus | ''
  limit?: number
  offset?: number
}

export interface AdminUserInput {
  name?: string
  email?: string
  birth_date?: string
  permission?: Permission
  status?: AccountStatus
  password?: string
}

export interface AdminEvent {
  id: number
  title: string
  starts_at: string
  ends_at: string
  active: boolean
  banner: string | null
  sport: Sport
  address: Address
  owner: { id: number; name: string; email: string }
  tickets_sold: number
}

export interface AdminEventFilters {
  q?: string
  sport_id?: number | ''
  state?: 'all' | 'active' | 'inactive'
  limit?: number
  offset?: number
}

export interface AdminStats {
  users: number
  organizers: number
  admins: number
  events_active: number
  events_upcoming: number
  registrations: number
  sports: number
  reports_open: number
  places_pending: number
}

export interface Plan {
  code: string
  name: string
  price: string
  max_events: number | null
  days: number
}

export interface MyPlan {
  plan: Plan
  expires_at: string | null
  active_events: number
}

export interface Place {
  id: number
  name: string
  address: string
  city: string
  uf: string
  lat: number
  lng: number
  description: string | null
  status: 'pendente' | 'aprovado' | 'recusado'
  created_at: string
  sports: { id: number; name: string }[]
  submitted_by_name: string | null
}

export interface PlaceMarker {
  id: number
  name: string
  lat: number
  lng: number
}

export interface PlaceNear extends Place {
  distance_km: number | null
}

export interface PlacePage {
  items: PlaceNear[]
  total: number
  limit: number
  offset: number
}

/** Região do mapa (caixa visível), ponto de referência e esporte. */
export type PlaceArea = {
  south?: number
  north?: number
  west?: number
  east?: number
  lat?: number
  lng?: number
  sport_id?: number
}

export interface PlaceInput {
  name: string
  address: string
  city: string
  uf: string
  lat: number
  lng: number
  description?: string
  sport_ids: number[]
}

export interface AppNotification {
  id: number
  title: string
  body: string
  link: string | null
  read_at: string | null
  created_at: string
}

export type ReportReason = 'enganoso' | 'ilegal' | 'ofensivo' | 'spam' | 'outro'
export type ReportStatus = 'aberta' | 'resolvida' | 'descartada'

export interface AdminReport {
  id: number
  reason: ReportReason
  details: string | null
  status: ReportStatus
  created_at: string
  resolved_at: string | null
  event_id: number
  event_title: string
  event_active: boolean
  owner_id: number
  owner_name: string
  reporter_name: string
  open_for_event: number
}

export interface AuditItem {
  id: number
  actor_name: string | null
  action: string
  target_type: string
  target_id: number | null
  detail: string | null
  created_at: string
}

export interface AuditPage {
  items: AuditItem[]
  total: number
  limit: number
  offset: number
}

export interface BatchResult {
  done: number
  failed: number[]
}

export interface Sponsor {
  id: number
  name: string
  url: string | null
  logo: string
}

export interface ResultRow {
  position: number
  name: string
  detail: string | null
}

export interface EventPhoto {
  id: number
  user_id: number
  path: string
  created_at: string
  status?: string
  flagged?: boolean
}

export interface PlaceReviewItem {
  rating: number
  comment: string | null
  author: string
  created_at: string
}

export interface PlaceReviewSummary {
  average: number | null
  count: number
  items: PlaceReviewItem[]
}

export interface SportSuggestion {
  id: number
  name: string
  status: string
  user_name: string
  created_at: string
}

export interface PublicProfile {
  id: number
  name: string
  icon: string | null
  banner: string | null
  member_since: string
  events_attended: number
  badges: Badge[]
  history: { event_id: number; title: string; sport: string; starts_at: string }[]
  photos: { path: string; kind: 'event' | 'place'; target_id: number; target_name: string }[]
}
