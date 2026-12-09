import { request } from './client'
import type {
  EventFilters,
  EventInput,
  EventItem,
  EventUpdateInput,
  EventPage,
  ProfileInput,
  Message,
  Registration,
  SignUpInput,
  Sport,
  Ticket,
  TicketInput,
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
  login: (email: string, password: string) =>
    request<Token>('/auth/token', { method: 'POST', form: { username: email, password } }),
  me: () => request<User>('/users/me'),
  uploadMyImage: (field: 'icon' | 'banner', file: File) =>
    request<User>(`/users/me/${field}`, { method: 'PUT', file }),
  myEvents: () => request<EventItem[]>('/users/me/events'),
  updateMe: (data: ProfileInput) => request<User>('/users/me', { method: 'PATCH', body: data }),
  changePassword: (current_password: string, new_password: string) =>
    request<void>('/users/me/password', { method: 'POST', body: { current_password, new_password } }),
  becomeOrganizer: () => request<User>('/users/me/organizer', { method: 'POST' }),
  removeMyImage: (field: 'icon' | 'banner') => request<User>(`/users/me/${field}`, { method: 'DELETE' }),

  // esportes e eventos
  listSports: () => request<Sport[]>('/sports'),
  listEvents: (filters: EventFilters = {}) => request<EventPage>('/events', { query: { ...filters } }),
  getEvent: (id: number) => request<EventItem>(`/events/${id}`),
  createEvent: (data: EventInput) => request<EventItem>('/events', { method: 'POST', body: data }),
  updateEvent: (id: number, data: EventUpdateInput) =>
    request<EventItem>(`/events/${id}`, { method: 'PATCH', body: data }),
  uploadEventBanner: (id: number, file: File) =>
    request<EventItem>(`/events/${id}/banner`, { method: 'PUT', file }),
  deleteEvent: (id: number) => request<void>(`/events/${id}`, { method: 'DELETE' }),

  // ingressos e inscrições
  listTickets: (eventId: number) => request<Ticket[]>(`/events/${eventId}/tickets`),
  createTicket: (eventId: number, data: TicketInput) =>
    request<Ticket>(`/events/${eventId}/tickets`, { method: 'POST', body: data }),
  updateTicket: (ticketId: number, data: Partial<TicketInput>) =>
    request<Ticket>(`/tickets/${ticketId}`, { method: 'PATCH', body: data }),
  register: (ticketId: number) =>
    request<Registration>(`/tickets/${ticketId}/registrations`, { method: 'POST' }),
  myRegistrations: () => request<Registration[]>('/users/me/registrations'),
  cancelRegistration: (id: number) => request<void>(`/registrations/${id}`, { method: 'DELETE' }),
}
