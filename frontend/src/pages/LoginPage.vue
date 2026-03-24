<script setup lang="ts">
import { ref } from 'vue'
import { useRouter, RouterLink } from 'vue-router'
import AuthLayout from '@/layouts/AuthLayout.vue'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()

const username = ref('')
const password = ref('')
const error = ref('')
const loading = ref(false)

async function handleLogin() {
  error.value = ''
  loading.value = true
  try {
    const result = await auth.login(username.value, password.value)
    if (result.success) {
      router.push('/dashboard')
    } else {
      error.value = result.error || 'Login failed'
    }
  } catch {
    error.value = 'An error occurred'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthLayout>
    <div class="rounded-2xl border p-8 shadow-lg" style="background: var(--card); border-color: var(--border);">
      <div class="text-center mb-8">
        <div class="text-4xl mb-3">🌿</div>
        <h1 class="text-2xl font-bold" style="font-family: Fraunces, serif;">Welcome back</h1>
        <p class="text-sm mt-1" style="color: var(--muted-foreground);">Sign in to your account</p>
      </div>

      <form @submit.prevent="handleLogin" class="space-y-4">
        <div>
          <label class="block text-sm font-medium mb-1.5">Username</label>
          <input v-model="username" type="text" required placeholder="your username"
            class="w-full px-3 py-2.5 rounded-xl border text-sm outline-none focus:ring-2 transition-all"
            style="background: var(--secondary); border-color: var(--border); color: var(--foreground); --tw-ring-color: var(--ring);" />
        </div>

        <div>
          <label class="block text-sm font-medium mb-1.5">Password</label>
          <input v-model="password" type="password" required placeholder="••••••••"
            class="w-full px-3 py-2.5 rounded-xl border text-sm outline-none focus:ring-2 transition-all"
            style="background: var(--secondary); border-color: var(--border); color: var(--foreground); --tw-ring-color: var(--ring);" />
        </div>

        <div v-if="error" class="text-sm px-3 py-2 rounded-xl"
          style="background: rgba(220,38,38,0.1); color: var(--destructive);">
          {{ error }}
        </div>

        <button type="submit" :disabled="loading"
          class="w-full py-2.5 rounded-full font-semibold text-sm text-white hover:opacity-90 transition-opacity disabled:opacity-50"
          style="background: var(--primary);">
          {{ loading ? 'Signing in…' : 'Sign In' }}
        </button>
      </form>

      <p class="text-center text-sm mt-6" style="color: var(--muted-foreground);">
        Don't have an account?
        <RouterLink to="/register" class="font-medium hover:opacity-80" style="color: var(--primary);">
          Sign up
        </RouterLink>
      </p>
    </div>
  </AuthLayout>
</template>
