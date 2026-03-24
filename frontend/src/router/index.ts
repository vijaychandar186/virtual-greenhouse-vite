import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: () => import('@/pages/AboutPage.vue'), meta: { public: true, title: 'Virtual Greenhouse' } },
    { path: '/login', component: () => import('@/pages/LoginPage.vue'), meta: { public: true, title: 'Sign In' } },
    { path: '/register', component: () => import('@/pages/RegisterPage.vue'), meta: { public: true, title: 'Create Account' } },
    { path: '/dashboard', component: () => import('@/pages/DashboardPage.vue'), meta: { title: 'Dashboard' } },
    { path: '/overview', component: () => import('@/pages/OverviewPage.vue'), meta: { title: 'Overview' } },
    { path: '/greenhouses', component: () => import('@/pages/GreenhousesPage.vue'), meta: { title: 'Greenhouses' } },
    { path: '/greenhouses/new', component: () => import('@/pages/GreenhouseFormPage.vue'), meta: { title: 'New Greenhouse' } },
    { path: '/greenhouses/:id', component: () => import('@/pages/GreenhouseDetailPage.vue'), meta: { title: 'Greenhouse' } },
    { path: '/greenhouses/:id/edit', component: () => import('@/pages/GreenhouseFormPage.vue'), meta: { title: 'Edit Greenhouse' } },
    { path: '/data', component: () => import('@/pages/DataPage.vue'), meta: { title: 'Sensor Data' } },
    { path: '/notifications', component: () => import('@/pages/NotificationsPage.vue'), meta: { title: 'Alert Rules' } },
    { path: '/schemas', component: () => import('@/pages/SchemasPage.vue'), meta: { title: 'Sensor Templates' } },
    { path: '/settings', component: () => import('@/pages/SettingsPage.vue'), meta: { title: 'Settings' } },
  ],
})

router.beforeEach(async (to) => {
  const title = to.meta.title as string | undefined
  document.title = title ? `${title} — Virtual Greenhouse` : 'Virtual Greenhouse'

  if (to.meta.public) return true

  const auth = useAuthStore()
  if (auth.isLoggedIn) return true

  const ok = await auth.fetchSession()
  if (!ok) return '/login'
  return true
})

export default router
