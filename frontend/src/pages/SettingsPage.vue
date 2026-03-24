<script setup lang="ts">
import { ref, onMounted } from 'vue'
import AppLayout from '@/layouts/AppLayout.vue'
import ConfirmModal from '@/components/ConfirmModal.vue'
import { api } from '@/api'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()

interface Settings {
  userid: number
  username: string
  email: string
  api_key: string
}

const settings = ref<Settings | null>(null)
const loading = ref(true)
const showApiKey = ref(false)
const copied = ref(false)
const confirmRotate = ref(false)
const rotating = ref(false)

onMounted(async () => {
  try {
    const data = await api.get('/api/spa/settings')
    settings.value = data
  } finally {
    loading.value = false
  }
})

async function copyApiKey() {
  if (!settings.value?.api_key) return
  await navigator.clipboard.writeText(settings.value.api_key)
  copied.value = true
  setTimeout(() => (copied.value = false), 2000)
}

async function rotateKey() {
  rotating.value = true
  try {
    const result = await api.post('/api/spa/rotate-key')
    if (result?.api_key) {
      if (settings.value) settings.value.api_key = result.api_key
      if (auth.user) auth.user.api_key = result.api_key
    }
  } finally {
    rotating.value = false
    confirmRotate.value = false
  }
}

const curlExample = (key: string) => `curl -X POST /api/data \\
  -H "X-API-Key: ${key}" \\
  -H "Content-Type: application/json" \\
  -d '{"greenhouse":"my-gh","schema":"climate","device":"pi-01","data":{"temperature_c":24.5}}'`
</script>

<template>
  <AppLayout active-page="settings">
    <div class="max-w-2xl mx-auto">
      <h1 class="text-3xl font-bold mb-8" style="font-family: Fraunces, serif;">Settings</h1>

      <div v-if="loading" class="text-center py-20" style="color: var(--muted-foreground);">Loading…</div>

      <template v-else-if="settings">
        <!-- Profile card -->
        <div class="rounded-2xl border p-6 mb-6" style="background: var(--card); border-color: var(--border);">
          <h2 class="font-bold text-lg mb-4" style="font-family: Fraunces, serif;">Profile</h2>
          <div class="flex items-center gap-4 mb-4">
            <div class="w-14 h-14 rounded-full flex items-center justify-center text-xl font-bold text-white"
              style="background: var(--primary);">
              {{ settings.username[0]?.toUpperCase() }}
            </div>
            <div>
              <div class="font-semibold text-lg">{{ settings.username }}</div>
              <div class="text-sm" style="color: var(--muted-foreground);">{{ settings.email || 'No email set' }}</div>
            </div>
          </div>
          <div class="grid grid-cols-2 gap-3 text-sm">
            <div class="rounded-xl p-3" style="background: var(--secondary);">
              <div class="text-xs mb-0.5" style="color: var(--muted-foreground);">Username</div>
              <div class="font-medium">{{ settings.username }}</div>
            </div>
            <div class="rounded-xl p-3" style="background: var(--secondary);">
              <div class="text-xs mb-0.5" style="color: var(--muted-foreground);">User ID</div>
              <div class="font-medium">{{ settings.userid }}</div>
            </div>
          </div>
        </div>

        <!-- API Key card -->
        <div class="rounded-2xl border p-6" style="background: var(--card); border-color: var(--border);">
          <h2 class="font-bold text-lg mb-1" style="font-family: Fraunces, serif;">API Key</h2>
          <p class="text-sm mb-4" style="color: var(--muted-foreground);">
            Use this key to authenticate your devices when sending sensor data.
          </p>

          <div class="flex gap-2 mb-4">
            <input
              :type="showApiKey ? 'text' : 'password'"
              :value="settings.api_key"
              readonly
              class="flex-1 px-3 py-2.5 rounded-xl border text-sm font-mono"
              style="background: var(--secondary); border-color: var(--border); color: var(--foreground);" />
            <button @click="showApiKey = !showApiKey"
              class="px-3 py-2.5 rounded-xl border text-sm hover:opacity-80"
              style="border-color: var(--border); color: var(--foreground);">
              {{ showApiKey ? 'Hide' : 'Show' }}
            </button>
            <button @click="copyApiKey"
              class="px-3 py-2.5 rounded-xl border text-sm hover:opacity-80 transition-all"
              :style="copied ? 'border-color: var(--primary); color: var(--primary);' : 'border-color: var(--border); color: var(--foreground);'">
              {{ copied ? 'Copied!' : 'Copy' }}
            </button>
          </div>

          <div class="rounded-xl p-4 mb-4" style="background: var(--muted);">
            <div class="text-xs font-medium mb-2" style="color: var(--muted-foreground);">Example usage:</div>
            <pre class="text-xs code-block" style="color: var(--foreground); font-family: ui-monospace, monospace;">{{ curlExample(showApiKey ? settings.api_key : '••••••••••••••••') }}</pre>
          </div>

          <button @click="confirmRotate = true"
            class="px-4 py-2 rounded-full text-sm font-medium border hover:opacity-80"
            style="border-color: rgba(220,38,38,0.3); color: var(--destructive);">
            Rotate Key
          </button>
          <p class="text-xs mt-2" style="color: var(--muted-foreground);">
            Rotating will invalidate your current key. All devices will need to be updated.
          </p>
        </div>
      </template>
    </div>

    <ConfirmModal
      :show="confirmRotate"
      title="Rotate API key?"
      message="This will generate a new API key and invalidate the current one. All devices using the current key will stop working until updated."
      confirm-label="Rotate Key"
      @confirm="rotateKey"
      @cancel="confirmRotate = false"
    />
  </AppLayout>
</template>
