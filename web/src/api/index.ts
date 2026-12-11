import { request } from './client'
import type {
  AdminEvent,
  AdminEventFilters,
  AdminPage,
  AdminReport,
  Place,
  PlaceInput,
  PlaceArea,
  PlaceMarker,
  PlacePage,
  AppNotification,
  MyPlan,
  Plan,
  AdminStats,
  ReportReason,
  AdminUser,
  AdminUserFilters,
  AdminUserInput,
  EventFilters,
  EventInput,
  AuditPage,
  PublicProfile,
  SportSuggestion,
  PlaceReviewSummary,
  EventPhoto,
  ResultRow,
  Sponsor,
  Badge,
  BatchResult,
  EventItem,
  EventQuestion,
  Organizer,
  ReferralInfo,
  SavedSearch,
  EventUpdateInput,
  EventPage,
  ProfileInput,
  Message,
  Attendee,
  CheckInResult,
  GroupRegistrationItem,
  Registration,
  SignUpInput,
  Sport,
  Ticket,
  TicketInput,
  AdminBalance,
  MyPayouts,
  PayoutRead,
  Coupon,
  CouponInput,
  CouponQuote,
  ReviewSummary,
  MyReview,
  Dashboard,
  WaitlistEntry,
  Token,
  User,
} from './types'

export * from './types'
export { ApiError } from './client'

export const api = {
  // autenticação
  signUp: (data: SignUpInput) => request<Message>('/auth/register', { method: 'POST', body: data }),
  verifyEmail: (token: string) => request<void>('/auth/verify-email', { method: 'POST', body: { token } }),
  resendVerification: (email: string) =>
    request<Message>('/auth/resend-verification', { method: 'POST', body: { email } }),
  forgotPassword: (email: string) => request<Message>('/auth/forgot-password', { method: 'POST', body: { email } }),
  resetPassword: (token: string, new_password: string) =>
    request<void>('/auth/reset-password', { method: 'POST', body: { token, new_password } }),
  requestEmailChange: (new_email: string, current_password: string) =>
    request<Message>('/users/me/email', { method: 'POST', body: { new_email, current_password } }),
  confirmEmailChange: (token: string) =>
    request<void>('/auth/confirm-email-change', { method: 'POST', body: { token } }),
  logout: () => request<void>('/auth/logout', { method: 'POST' }),
  login: (email: string, password: string) =>
    request<Token>('/auth/token', { method: 'POST', form: { username: email, password } }),
  me: () => request<User>('/users/me'),
  uploadMyImage: (field: 'icon' | 'banner', file: File) =>
    request<User>(`/users/me/${field}`, { method: 'PUT', file }),
  myEvents: () => request<EventItem[]>('/users/me/events'),
  updateMe: (data: ProfileInput) => request<User>('/users/me', { method: 'PATCH', body: data }),
  changePassword: (current_password: string, new_password: string) =>
    request<void>('/users/me/password', { method: 'POST', body: { current_password, new_password } }),
  exportMyData: () => request<Record<string, unknown>>('/users/me/export'),
  deleteMyAccount: (password: string) =>
    request<void>('/users/me/delete', { method: 'POST', body: { password } }),
  becomeOrganizer: () => request<User>('/users/me/organizer', { method: 'POST' }),
  removeMyImage: (field: 'icon' | 'banner') => request<User>(`/users/me/${field}`, { method: 'DELETE' }),

  // administração (só administrador)
  notifications: () => request<{ items: AppNotification[]; unread: number }>('/users/me/notifications'),
  markNotificationRead: (id: number) => request<void>(`/users/me/notifications/${id}/read`, { method: 'POST' }),
  markAllNotificationsRead: () => request<void>('/users/me/notifications/read', { method: 'POST' }),
  listPlaces: (sportId?: number) => request<Place[]>('/places', { query: { ...(sportId && { sport_id: sportId }) } }),
  placeMarkers: (area: PlaceArea) => request<PlaceMarker[]>('/places/map', { query: area }),
  searchPlaces: (area: PlaceArea & { limit?: number; offset?: number }) => request<PlacePage>('/places/search', { query: area }),
  getPlace: (id: number) => request<Place>(`/places/${id}`),
  suggestPlace: (data: PlaceInput) => request<Place>('/places', { method: 'POST', body: data }),
  adminPlaces: (status: string) => request<Place[]>('/admin/places', { query: { status } }),
  adminPlaceAction: (id: number, action: 'approve' | 'reject' | 'delete') =>
    request<void>(`/admin/places/${id}`, { method: 'POST', body: { action } }),
  listPlans: () => request<Plan[]>('/plans'),
  myPlan: () => request<MyPlan>('/users/me/plan'),
  planCheckout: (plan: string) =>
    request<{ payment_id: number; checkout_url: string }>('/users/me/plan/checkout', { method: 'POST', body: { plan } }),
  syncPlanPayment: () => request<MyPlan>('/users/me/plan/sync', { method: 'POST' }),
  reportEvent: (eventId: number, reason: ReportReason, details?: string) =>
    request<void>(`/events/${eventId}/reports`, { method: 'POST', body: { reason, ...(details && { details }) } }),
  adminReports: (f: { status?: string; limit?: number; offset?: number } = {}) =>
    request<AdminPage<AdminReport>>('/admin/reports', { query: { ...f } }),
  listSponsors: (eventId: number) => request<Sponsor[]>(`/events/${eventId}/sponsors`),
  addSponsor: (eventId: number, file: File, name: string, url: string) =>
    request<Sponsor>(`/events/${eventId}/sponsors`, { method: 'POST', file, fields: { name, ...(url && { url }) } }),
  removeSponsor: (id: number) => request<void>(`/sponsors/${id}`, { method: 'DELETE' }),
  listResults: (eventId: number) => request<ResultRow[]>(`/events/${eventId}/results`),
  setResults: (eventId: number, items: { name: string; detail?: string }[]) =>
    request<ResultRow[]>(`/events/${eventId}/results`, { method: 'PUT', body: { items } }),
  listPhotos: (eventId: number) => request<EventPhoto[]>(`/events/${eventId}/photos`),
  addPhoto: (eventId: number, file: File) => request<EventPhoto>(`/events/${eventId}/photos`, { method: 'POST', file }),
  removePhoto: (id: number) => request<void>(`/photos/${id}`, { method: 'DELETE' }),
  placeReviews: (id: number) => request<PlaceReviewSummary>(`/places/${id}/reviews`),
  reviewPlace: (id: number, rating: number, comment: string) =>
    request<void>(`/places/${id}/reviews`, { method: 'PUT', body: { rating, ...(comment && { comment }) } }),
  placePhotos: (id: number) => request<EventPhoto[]>(`/places/${id}/photos`),
  addPlacePhoto: (id: number, file: File) => request<EventPhoto>(`/places/${id}/photos`, { method: 'POST', file }),
  removePlacePhoto: (id: number) => request<void>(`/place-photos/${id}`, { method: 'DELETE' }),
  pushConfig: () => request<{ public_key: string }>('/push/config'),
  pushSubscribe: (sub: { endpoint: string; keys: { p256dh: string; auth: string } }) =>
    request<void>('/push/subscribe', { method: 'POST', body: sub }),
  pushUnsubscribe: (endpoint: string) => request<void>('/push/unsubscribe', { method: 'POST', body: { endpoint } }),
  pendingPhotos: (eventId: number) => request<EventPhoto[]>(`/events/${eventId}/photos/pending`),
  moderatePhoto: (id: number, action: 'approve' | 'reject') => request<void>(`/photos/${id}/moderate`, { method: 'POST', body: { action } }),
  reportPhoto: (id: number) => request<void>(`/photos/${id}/report`, { method: 'POST' }),
  reportPlacePhoto: (id: number) => request<void>(`/place-photos/${id}/report`, { method: 'POST' }),
  adminPlacePhotos: (limit: number, offset: number) => request<AdminPage<EventPhoto>>('/admin/place-photos', { query: { limit, offset } }),
  adminModeratePlacePhoto: (id: number, action: 'approve' | 'reject') =>
    request<void>(`/admin/place-photos/${id}`, { method: 'POST', body: { action } }),
  suggestSport: (name: string) => request<{ detail: string }>('/sports/suggestions', { method: 'POST', body: { name } }),
  adminSportSuggestions: (limit: number, offset: number) =>
    request<AdminPage<SportSuggestion>>('/admin/sport-suggestions', { query: { limit, offset } }),
  adminDecideSportSuggestion: (id: number, action: 'approve' | 'reject') =>
    request<void>(`/admin/sport-suggestions/${id}`, { method: 'POST', body: { action } }),
  publicProfile: (id: number) => request<PublicProfile>(`/users/${id}/public`),
  adminAudit: (limit: number, offset: number) => request<AuditPage>('/admin/audit', { query: { limit, offset } }),
  adminReportsBatch: (ids: number[], action: 'dismiss' | 'remove_event') =>
    request<BatchResult>('/admin/reports-batch', { method: 'POST', body: { ids, action } }),
  adminReportAction: (id: number, action: 'dismiss' | 'remove_event') =>
    request<void>(`/admin/reports/${id}`, { method: 'POST', body: { action } }),
  adminStats: () => request<AdminStats>('/admin/stats'),
  adminUsers: (f: AdminUserFilters = {}) => request<AdminPage<AdminUser>>('/admin/users', { query: { ...f } }),
  adminUser: (id: number) => request<AdminUser>(`/admin/users/${id}`),
  adminCreateUser: (data: AdminUserInput & { name: string; email: string; password: string }) =>
    request<AdminUser>('/admin/users', { method: 'POST', body: data }),
  adminUpdateUser: (id: number, data: AdminUserInput) =>
    request<AdminUser>(`/admin/users/${id}`, { method: 'PATCH', body: data }),
  adminDeleteUser: (id: number) => request<void>(`/admin/users/${id}`, { method: 'DELETE' }),
  adminEvents: (f: AdminEventFilters = {}) => request<AdminPage<AdminEvent>>('/admin/events', { query: { ...f } }),
  adminRestoreEvent: (id: number) => request<void>(`/admin/events/${id}/restore`, { method: 'POST' }),
  createSport: (name: string) => request<Sport>('/sports', { method: 'POST', body: { name } }),
  renameSport: (id: number, name: string) => request<Sport>(`/sports/${id}`, { method: 'PATCH', body: { name } }),
  deleteSport: (id: number) => request<void>(`/sports/${id}`, { method: 'DELETE' }),
  uploadSportImage: (id: number, field: 'icon' | 'banner', file: File) =>
    request<Sport>(`/sports/${id}/${field}`, { method: 'PUT', file }),
  removeSportImage: (id: number, field: 'icon' | 'banner') =>
    request<Sport>(`/sports/${id}/${field}`, { method: 'DELETE' }),

  // esportes e eventos
  listSports: () => request<Sport[]>('/sports'),
  listEvents: (filters: EventFilters = {}) => request<EventPage>('/events', { query: { ...filters } }),
  getEvent: (id: number) => request<EventItem>(`/events/${id}`),
  createEvent: (data: EventInput) => request<EventItem>('/events', { method: 'POST', body: data }),
  updateEvent: (id: number, data: EventUpdateInput) =>
    request<EventItem>(`/events/${id}`, { method: 'PATCH', body: data }),
  uploadEventBanner: (id: number, file: File) =>
    request<EventItem>(`/events/${id}/banner`, { method: 'PUT', file }),
  repeatEvent: (id: number, data: { frequency: 'semanal' | 'quinzenal' | 'mensal'; count: number }) =>
    request<EventItem[]>(`/events/${id}/repeat`, { method: 'POST', body: data }),
  cloneEvent: (id: number) => request<EventItem>(`/events/${id}/clone`, { method: 'POST' }),
  deleteEvent: (id: number) => request<void>(`/events/${id}`, { method: 'DELETE' }),

  // ingressos e inscrições
  listTickets: (eventId: number) => request<Ticket[]>(`/events/${eventId}/tickets`),
  createTicket: (eventId: number, data: TicketInput) =>
    request<Ticket>(`/events/${eventId}/tickets`, { method: 'POST', body: data }),
  updateTicket: (ticketId: number, data: Partial<TicketInput>) =>
    request<Ticket>(`/tickets/${ticketId}`, { method: 'PATCH', body: data }),
  setTicketBatches: (ticketId: number, batches: { quantity: number; value: string }[]) =>
    request<Ticket>(`/tickets/${ticketId}/batches`, { method: 'PUT', body: { batches } }),
  register: (ticketId: number) =>
    request<Registration>(`/tickets/${ticketId}/registrations`, { method: 'POST' }),
  registerGroup: (ticketId: number, emails: string[]) =>
    request<GroupRegistrationItem[]>(`/tickets/${ticketId}/registrations/group`, {
      method: 'POST',
      body: { emails },
    }),
  myRegistrations: () => request<Registration[]>('/users/me/registrations'),
  eventReviews: (id: number) => request<ReviewSummary>(`/events/${id}/reviews`),
  myReview: (id: number) => request<MyReview>(`/events/${id}/reviews/me`),
  saveReview: (id: number, data: { rating: number; comment?: string | null }) =>
    request<void>(`/events/${id}/reviews/me`, { method: 'PUT', body: data }),
  deleteReview: (id: number) => request<void>(`/events/${id}/reviews/me`, { method: 'DELETE' }),
  myPayouts: () => request<MyPayouts>('/users/me/payouts'),
  setPix: (pix_key: string | null) => request<void>('/users/me/pix', { method: 'PUT', body: { pix_key } }),
  adminPayouts: (status: string | undefined, limit: number, offset: number) =>
    request<AdminPage<AdminBalance>>('/admin/payouts', { query: { status, limit, offset } }),
  adminPayoutHistory: (limit: number, offset: number) =>
    request<AdminPage<PayoutRead>>('/admin/payouts/history', { query: { limit, offset } }),
  registerPayout: (data: { event_id: number; amount: string | number; note?: string | null }) =>
    request<PayoutRead>('/admin/payouts', { method: 'POST', body: data }),
  myDashboard: () => request<Dashboard>('/users/me/dashboard'),
  myFavorites: () => request<EventItem[]>('/users/me/favorites'),
  favoriteEvent: (id: number) => request<void>(`/events/${id}/favorite`, { method: 'PUT' }),
  unfavoriteEvent: (id: number) => request<void>(`/events/${id}/favorite`, { method: 'DELETE' }),
  getOrganizer: (id: number) => request<Organizer>(`/organizers/${id}`),
  followStatus: (id: number) => request<{ following: boolean }>(`/organizers/${id}/follow`),
  followOrganizer: (id: number) => request<void>(`/organizers/${id}/follow`, { method: 'PUT' }),
  unfollowOrganizer: (id: number) => request<void>(`/organizers/${id}/follow`, { method: 'DELETE' }),
  myFollowing: () => request<Organizer[]>('/users/me/following'),
  listSavedSearches: () => request<SavedSearch[]>('/users/me/saved-searches'),
  createSavedSearch: (data: { sport_id?: number; uf?: string; city?: string; q?: string }) =>
    request<SavedSearch>('/users/me/saved-searches', { method: 'POST', body: data }),
  deleteSavedSearch: (id: number) => request<void>(`/users/me/saved-searches/${id}`, { method: 'DELETE' }),
  getMyReferral: () => request<ReferralInfo>('/users/me/referral'),
  myBadges: () => request<Badge[]>('/users/me/badges'),
  listQuestions: (eventId: number) => request<EventQuestion[]>(`/events/${eventId}/questions`),
  askQuestion: (eventId: number, question: string) =>
    request<EventQuestion>(`/events/${eventId}/questions`, { method: 'POST', body: { question } }),
  answerQuestion: (id: number, answer: string) =>
    request<EventQuestion>(`/questions/${id}/answer`, { method: 'PUT', body: { answer } }),
  myWaitlist: () => request<WaitlistEntry[]>('/users/me/waitlist'),
  joinWaitlist: (ticketId: number) => request<WaitlistEntry>(`/tickets/${ticketId}/waitlist`, { method: 'POST' }),
  leaveWaitlist: (ticketId: number) => request<void>(`/tickets/${ticketId}/waitlist`, { method: 'DELETE' }),
  claimWaitlist: (ticketId: number) => request<Registration>(`/tickets/${ticketId}/waitlist/claim`, { method: 'POST' }),
  checkIn: (eventId: number, code: string) =>
    request<CheckInResult>(`/events/${eventId}/check-in`, { method: 'POST', body: { code } }),
  attendees: (eventId: number) => request<Attendee[]>(`/events/${eventId}/attendees`),
  startPayment: (registrationId: number) =>
    request<{ payment_id: number | null; checkout_url: string | null; paid: boolean }>(`/registrations/${registrationId}/payment`, { method: 'POST' }),
  applyCoupon: (registrationId: number, code: string) =>
    request<CouponQuote>(`/registrations/${registrationId}/coupon`, { method: 'PUT', body: { code } }),
  removeCoupon: (registrationId: number) => request<void>(`/registrations/${registrationId}/coupon`, { method: 'DELETE' }),
  eventCoupons: (eventId: number) => request<Coupon[]>(`/events/${eventId}/coupons`),
  createCoupon: (eventId: number, data: CouponInput) =>
    request<Coupon>(`/events/${eventId}/coupons`, { method: 'POST', body: data }),
  deactivateCoupon: (id: number) => request<void>(`/coupons/${id}`, { method: 'DELETE' }),
  syncPayment: (registrationId: number) =>
    request<Registration>(`/registrations/${registrationId}/payment/sync`, { method: 'POST' }),
  simulatePayment: (paymentId: number) => request<void>(`/payments/${paymentId}/simulate`, { method: 'POST' }),
  refundRegistration: (registrationId: number) => request<void>(`/registrations/${registrationId}/refund`, { method: 'POST' }),
  cancelRegistration: (id: number) => request<void>(`/registrations/${id}`, { method: 'DELETE' }),
  transferRegistration: (id: number, toEmail: string) =>
    request<Registration>(`/registrations/${id}/transfer`, { method: 'POST', body: { to_email: toEmail } }),
}
