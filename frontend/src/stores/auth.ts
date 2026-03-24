import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { api } from '@/api'

interface User {
  userid: number
  username: string
  email: string
  api_key: string
}

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const isLoggedIn = computed(() => user.value !== null)

  async function fetchSession() {
    try {
      const data = await api.get('/api/spa/session')
      if (data && data.user?.userid) {
        user.value = data.user
        return true
      } else {
        user.value = null
        return false
      }
    } catch {
      user.value = null
      return false
    }
  }

  async function login(username: string, password: string) {
    const data = await api.post('/api/spa/login', { username, password })
    if (data && data.ok && data.user?.userid) {
      user.value = data.user
      return { success: true }
    }
    return { success: false, error: data?.error || 'Login failed' }
  }

  async function logout() {
    try {
      await api.post('/api/spa/logout')
    } finally {
      user.value = null
    }
  }

  async function register(username: string, password: string, email: string) {
    const data = await api.post('/api/spa/register', { username, password, email })
    if (data && data.ok) {
      return { success: true }
    }
    return { success: false, error: data?.error || 'Registration failed' }
  }

  return { user, isLoggedIn, fetchSession, login, logout, register }
})
