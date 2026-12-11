import { createRouter, createWebHistory, type RouteLocationNormalized } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

declare module 'vue-router' {
  interface RouteMeta {
    requiresAuth?: boolean
    requiresOrganizer?: boolean
    requiresAdmin?: boolean
    guestOnly?: boolean
  }
}

export const routes = [
  { path: '/', name: 'home', component: () => import('@/views/HomeView.vue') },
  {
    path: '/events/new',
    name: 'event-new',
    component: () => import('@/views/EventFormView.vue'),
    meta: { requiresAuth: true, requiresOrganizer: true },
  },
  {
    path: '/events/:id(\\d+)/check-in',
    name: 'event-checkin',
    component: () => import('@/views/CheckInView.vue'),
    props: (route: RouteLocationNormalized) => ({ id: Number(route.params.id) }),
    meta: { requiresAuth: true, requiresOrganizer: true },
  },
  {
    path: '/events/:id(\\d+)/edit',
    name: 'event-edit',
    component: () => import('@/views/EventFormView.vue'),
    props: (route: RouteLocationNormalized) => ({ id: Number(route.params.id) }),
    meta: { requiresAuth: true, requiresOrganizer: true },
  },
  {
    path: '/events/:id(\\d+)',
    name: 'event',
    component: () => import('@/views/EventView.vue'),
    props: (route: RouteLocationNormalized) => ({ id: Number(route.params.id) }),
  },
  {
    path: '/u/:id(\\d+)',
    name: 'public-profile',
    component: () => import('@/views/PublicProfileView.vue'),
    props: (route: RouteLocationNormalized) => ({ id: Number(route.params.id) }),
  },
  {
    path: '/me/events',
    name: 'my-events',
    component: () => import('@/views/MyEventsView.vue'),
    meta: { requiresAuth: true, requiresOrganizer: true },
  },
  {
    path: '/me/painel',
    name: 'dashboard',
    component: () => import('@/views/DashboardView.vue'),
    meta: { requiresAuth: true, requiresOrganizer: true },
  },
  {
    path: '/me/registrations',
    name: 'my-registrations',
    component: () => import('@/views/MyRegistrationsView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/me/favorites',
    name: 'favorites',
    component: () => import('@/views/FavoritesView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/me',
    name: 'profile',
    component: () => import('@/views/ProfileView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/LoginView.vue'),
    meta: { guestOnly: true },
  },
  {
    path: '/notificacoes',
    name: 'notifications',
    component: () => import('@/views/NotificationsView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/pratique',
    name: 'practice',
    component: () => import('@/views/PracticeView.vue'),
  },
  {
    path: '/planos',
    name: 'plans',
    component: () => import('@/views/PlansView.vue'),
  },
  {
    path: '/termos',
    name: 'terms',
    component: () => import('@/views/TermsView.vue'),
  },
  {
    path: '/privacidade',
    name: 'privacy',
    component: () => import('@/views/PrivacyView.vue'),
  },
  {
    path: '/pay/fake/:id(\\d+)',
    name: 'pay-fake',
    component: () => import('@/views/FakePayView.vue'),
    props: (route: RouteLocationNormalized) => ({ id: Number(route.params.id) }),
    meta: { requiresAuth: true },
  },
  {
    path: '/register',
    name: 'register',
    component: () => import('@/views/RegisterView.vue'),
    meta: { guestOnly: true },
  },
  { path: '/admin', name: 'admin', component: () => import('@/views/admin/AdminHomeView.vue'), meta: { requiresAuth: true, requiresAdmin: true } },
  { path: '/admin/users', name: 'admin-users', component: () => import('@/views/admin/AdminUsersView.vue'), meta: { requiresAuth: true, requiresAdmin: true } },
  { path: '/admin/users/new', name: 'admin-user-new', component: () => import('@/views/admin/AdminUserFormView.vue'), meta: { requiresAuth: true, requiresAdmin: true } },
  {
    path: '/admin/users/:id(\\d+)',
    name: 'admin-user',
    component: () => import('@/views/admin/AdminUserFormView.vue'),
    props: (route: RouteLocationNormalized) => ({ id: Number(route.params.id) }),
    meta: { requiresAuth: true, requiresAdmin: true },
  },
  { path: '/admin/events', name: 'admin-events', component: () => import('@/views/admin/AdminEventsView.vue'), meta: { requiresAuth: true, requiresAdmin: true } },
  { path: '/admin/payouts', name: 'admin-payouts', component: () => import('@/views/admin/AdminPayoutsView.vue'), meta: { requiresAuth: true, requiresAdmin: true } },
  { path: '/admin/reports', name: 'admin-reports', component: () => import('@/views/admin/AdminReportsView.vue'), meta: { requiresAuth: true, requiresAdmin: true } },
  { path: '/admin/places', name: 'admin-places', component: () => import('@/views/admin/AdminPlacesView.vue'), meta: { requiresAuth: true, requiresAdmin: true } },
  { path: '/admin/sports', name: 'admin-sports', component: () => import('@/views/admin/AdminSportsView.vue'), meta: { requiresAuth: true, requiresAdmin: true } },
  { path: '/admin/audit', name: 'admin-audit', component: () => import('@/views/admin/AdminAuditView.vue'), meta: { requiresAuth: true, requiresAdmin: true } },
  {
    path: '/forgot-password',
    name: 'forgot-password',
    component: () => import('@/views/ForgotPasswordView.vue'),
    meta: { guestOnly: true },
  },
  { path: '/reset-password', name: 'reset-password', component: () => import('@/views/ResetPasswordView.vue') },
  {
    path: '/verify-email',
    name: 'verify-email',
    component: () => import('@/views/EmailLinkView.vue'),
    props: { kind: 'verify' },
  },
  {
    path: '/confirm-email',
    name: 'confirm-email',
    component: () => import('@/views/EmailLinkView.vue'),
    props: { kind: 'change' },
  },
  { path: '/:pathMatch(.*)*', name: 'not-found', component: () => import('@/views/NotFoundView.vue') },
]

export const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 }),
})

export function guard(to: RouteLocationNormalized) {
  const auth = useAuthStore()
  if (to.meta.requiresAuth && !auth.isLoggedIn) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  if (to.meta.requiresAdmin && !auth.isAdmin) {
    return { name: 'home' }
  }
  if (to.meta.requiresOrganizer && !auth.canOrganize) {
    return { name: 'home' }
  }
  if (to.meta.guestOnly && auth.isLoggedIn) {
    return { name: 'home' }
  }
  return true
}

router.beforeEach(guard)
