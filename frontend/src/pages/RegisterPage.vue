<script setup lang="ts">
import { ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import AuthLayout from '@/layouts/AuthLayout.vue'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()

const username = ref('')
const password = ref('')
const email = ref('')
const error = ref('')
const success = ref('')
const loading = ref(false)

async function handleRegister() {
  error.value = ''
  success.value = ''
  loading.value = true
  try {
    const result = await auth.register(username.value, password.value, email.value)
    if (result.success) {
      success.value = 'Account created! Redirecting…'
      setTimeout(() => router.push('/login'), 1500)
    } else {
      error.value = result.error || 'Registration failed'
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
        <h1 class="text-2xl font-bold" style="font-family: Fraunces, serif;">Create your account</h1>
        <p class="text-sm mt-1" style="color: var(--muted-foreground);">Start monitoring your greenhouse</p>
      </div>

      <form @submit.prevent="handleRegister" class="space-y-4">
        <div>
          <label class="block text-sm font-medium mb-1.5">Username</label>
          <input v-model="username" type="text" required placeholder="your_username"
            class="w-full px-3 py-2.5 rounded-xl border text-sm outline-none focus:ring-2 transition-all"
            style="background: var(--secondary); border-color: var(--border); color: var(--foreground);" />
        </div>

        <div>
          <label class="block text-sm font-medium mb-1.5">Email</label>
          <input v-model="email" type="email" placeholder="you@example.com"
            class="w-full px-3 py-2.5 rounded-xl border text-sm outline-none focus:ring-2 transition-all"
            style="background: var(--secondary); border-color: var(--border); color: var(--foreground);" />
        </div>

        <div>
          <label class="block text-sm font-medium mb-1.5">Password</label>
          <input v-model="password" type="password" required placeholder="••••••••"
            class="w-full px-3 py-2.5 rounded-xl border text-sm outline-none focus:ring-2 transition-all"
            style="background: var(--secondary); border-color: var(--border); color: var(--foreground);" />
        </div>

        <div v-if="error" class="text-sm px-3 py-2 rounded-xl"
          style="background: rgba(220,38,38,0.1); color: var(--destructive);">
          {{ error }}
        </div>

        <div v-if="success" class="text-sm px-3 py-2 rounded-xl"
          style="background: rgba(34,197,94,0.1); color: oklch(0.5 0.18 150);">
          {{ success }}
        </div>

        <button type="submit" :disabled="loading"
          class="w-full py-2.5 rounded-full font-semibold text-sm text-white hover:opacity-90 transition-opacity disabled:opacity-50"
          style="background: var(--primary);">
          {{ loading ? 'Creating account…' : 'Sign Up' }}
        </button>
      </form>

      <p class="text-center text-sm mt-6" style="color: var(--muted-foreground);">
        Already have an account?
        <RouterLink to="/login" class="font-medium hover:opacity-80" style="color: var(--primary);">
          Sign in
        </RouterLink>
      </p>
    </div>
  </AuthLayout>
</template>
