import { createRouter, createWebHistory, type RouteLocationNormalized } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

declare module 'vue-router' {
  interface RouteMeta {
    requiresAuth?: boolean
    requiresOrganizer?: boolean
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
    path: '/me/events',
    name: 'my-events',
    component: () => import('@/views/MyEventsView.vue'),
    meta: { requiresAuth: true, requiresOrganizer: true },
  },
  {
    path: '/me/registrations',
    name: 'my-registrations',
    component: () => import('@/views/MyRegistrationsView.vue'),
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
    path: '/register',
    name: 'register',
    component: () => import('@/views/RegisterView.vue'),
    meta: { guestOnly: true },
  },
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
  if (to.meta.requiresOrganizer && !auth.canOrganize) {
    return { name: 'home' }
  }
  if (to.meta.guestOnly && auth.isLoggedIn) {
    return { name: 'home' }
  }
  return true
}

router.beforeEach(guard)
