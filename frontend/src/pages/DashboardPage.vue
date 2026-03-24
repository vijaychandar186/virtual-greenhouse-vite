<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { RouterLink } from 'vue-router'
import AppLayout from '@/layouts/AppLayout.vue'
import { useAuthStore } from '@/stores/auth'
import { api } from '@/api'

const auth = useAuthStore()

interface Alert {
  alert_id: number
  field: string
  value: number
  condition: string
  threshold: number
  message: string
  greenhouse_name: string
  triggered_at: string
}

interface GreenhouseStatus {
  greenhouse_id: number
  greenhouse_name: string
  location: string
  latest: {
    schema_name: string
    recorded_at: string
    data: Record<string, any>
    device_id: string
  } | null
}

interface DashboardData {
  greenhouses_count: number
  schemas_count: number
  total_readings: number
  total_devices: number
  unacked_alerts: Alert[]
  greenhouses: GreenhouseStatus[]
}

const data = ref<DashboardData | null>(null)
const loading = ref(true)

onMounted(async () => {
  try {
    data.value = await api.get('/api/spa/dashboard')
  } finally {
    loading.value = false
  }
})

function fmt(ts: string) {
  return ts?.slice(0, 16).replace('T', ' ') ?? ''
}
</script>

<template>
  <AppLayout active-page="dashboard">
    <div class="max-w-5xl mx-auto">
      <!-- Header -->
      <div class="mb-8">
        <p class="text-xs font-medium uppercase tracking-widest mb-1" style="color: var(--muted-foreground);">Home</p>
        <h1 class="text-3xl font-bold" style="font-family: Fraunces, serif;">
          Welcome, {{ auth.user?.username }}
        </h1>
      </div>

      <div v-if="loading" class="text-center py-20" style="color: var(--muted-foreground);">Loading…</div>

      <template v-else-if="data">
        <!-- Onboarding banner -->
        <div v-if="data.greenhouses_count === 0"
          class="rounded-2xl border p-6 mb-8"
          style="background: var(--accent); border-color: var(--border);">
          <h2 class="font-bold text-lg mb-4" style="font-family: Fraunces, serif;">Get started in 3 steps</h2>
          <div class="grid md:grid-cols-3 gap-4">
            <div class="rounded-xl p-4" style="background: var(--card);">
              <div class="font-bold text-lg mb-1" style="color: var(--primary);">1</div>
              <div class="font-medium text-sm">Create a greenhouse</div>
              <p class="text-xs mt-1" style="color: var(--muted-foreground);">Add your first growing environment</p>
              <RouterLink to="/greenhouses/new"
                class="inline-block mt-3 px-3 py-1.5 rounded-full text-xs font-medium text-white"
                style="background: var(--primary);">
                + New Greenhouse
              </RouterLink>
            </div>
            <div class="rounded-xl p-4" style="background: var(--card);">
              <div class="font-bold text-lg mb-1" style="color: var(--primary);">2</div>
              <div class="font-medium text-sm">Define a sensor schema</div>
              <p class="text-xs mt-1" style="color: var(--muted-foreground);">Choose a template or build your own</p>
              <RouterLink to="/schemas"
                class="inline-block mt-3 px-3 py-1.5 rounded-full text-xs font-medium text-white"
                style="background: var(--primary);">
                Manage Schemas
              </RouterLink>
            </div>
            <div class="rounded-xl p-4" style="background: var(--card);">
              <div class="font-bold text-lg mb-1" style="color: var(--primary);">3</div>
              <div class="font-medium text-sm">Send sensor data</div>
              <p class="text-xs mt-1" style="color: var(--muted-foreground);">POST data via the API with your API key</p>
              <RouterLink to="/settings"
                class="inline-block mt-3 px-3 py-1.5 rounded-full text-xs font-medium text-white"
                style="background: var(--primary);">
                Get API Key
              </RouterLink>
            </div>
          </div>
        </div>

        <!-- Stats grid -->
        <div class="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          <div class="rounded-2xl border p-5" style="background: var(--card); border-color: var(--border);">
            <div class="text-2xl font-bold" style="color: var(--primary);">{{ data.greenhouses_count }}</div>
            <div class="text-sm mt-1" style="color: var(--muted-foreground);">Greenhouses</div>
          </div>
          <div class="rounded-2xl border p-5" style="background: var(--card); border-color: var(--border);">
            <div class="text-2xl font-bold" style="color: var(--primary);">{{ data.schemas_count }}</div>
            <div class="text-sm mt-1" style="color: var(--muted-foreground);">Schemas</div>
          </div>
          <div class="rounded-2xl border p-5" style="background: var(--card); border-color: var(--border);">
            <div class="text-2xl font-bold" style="color: var(--primary);">{{ data.total_readings }}</div>
            <div class="text-sm mt-1" style="color: var(--muted-foreground);">Total Readings</div>
          </div>
          <div class="rounded-2xl border p-5" style="background: var(--card); border-color: var(--border);">
            <div class="text-2xl font-bold" style="color: var(--primary);">{{ data.total_devices }}</div>
            <div class="text-sm mt-1" style="color: var(--muted-foreground);">Devices</div>
          </div>
        </div>

        <!-- Unacknowledged alerts -->
        <div v-if="data.unacked_alerts?.length" class="mb-8">
          <h2 class="text-lg font-bold mb-3" style="font-family: Fraunces, serif;">
            Unacknowledged Alerts
            <span class="ml-2 text-sm px-2 py-0.5 rounded-full" style="background: rgba(220,38,38,0.15); color: var(--destructive);">
              {{ data.unacked_alerts.length }}
            </span>
          </h2>
          <div class="space-y-2">
            <div v-for="alert in data.unacked_alerts" :key="alert.alert_id"
              class="rounded-xl border px-4 py-3 flex items-start justify-between gap-4"
              style="background: rgba(254,226,226,0.4); border-color: rgba(220,38,38,0.2);">
              <div>
                <div class="font-medium text-sm">{{ alert.greenhouse_name }} — {{ alert.field }} {{ alert.condition }} {{ alert.threshold }}</div>
                <div class="text-sm mt-0.5" style="color: var(--muted-foreground);">{{ alert.message }}</div>
                <div class="text-xs mt-1" style="color: var(--muted-foreground);">{{ fmt(alert.triggered_at) }}</div>
              </div>
              <span class="text-xs px-2 py-0.5 rounded-full shrink-0" style="background: rgba(220,38,38,0.15); color: var(--destructive);">
                Unacked
              </span>
            </div>
          </div>
        </div>

        <!-- Greenhouse cards -->
        <div v-if="data.greenhouses?.length">
          <h2 class="text-lg font-bold mb-4" style="font-family: Fraunces, serif;">Greenhouse Status</h2>
          <div class="grid md:grid-cols-2 gap-4">
            <div v-for="gh in data.greenhouses" :key="gh.greenhouse_id"
              class="rounded-2xl border p-5" style="background: var(--card); border-color: var(--border);">
              <div class="flex items-center justify-between mb-3">
                <RouterLink :to="`/greenhouses/${gh.greenhouse_id}`"
                  class="font-bold hover:opacity-70 transition-opacity" style="font-family: Fraunces, serif;">
                  {{ gh.greenhouse_name }}
                </RouterLink>
                <span v-if="gh.latest" class="text-xs px-2 py-0.5 rounded-full"
                  style="background: var(--secondary); color: var(--secondary-foreground);">
                  {{ gh.latest.schema_name }}
                </span>
              </div>
              <div v-if="gh.latest">
                <div class="grid grid-cols-3 gap-2 mb-3">
                  <div v-for="(val, key) in Object.fromEntries(Object.entries(gh.latest.data).slice(0,3))"
                    :key="key" class="rounded-xl p-2.5 text-center" style="background: var(--secondary);">
                    <div class="text-lg font-bold" style="color: var(--primary);">{{ val }}</div>
                    <div class="text-xs truncate" style="color: var(--muted-foreground);">{{ key }}</div>
                  </div>
                </div>
                <div class="text-xs" style="color: var(--muted-foreground);">
                  {{ fmt(gh.latest.recorded_at) }} · {{ gh.latest.device_id }}
                </div>
              </div>
              <div v-else class="text-sm py-4 text-center" style="color: var(--muted-foreground);">No readings yet</div>
            </div>
          </div>
        </div>
      </template>
    </div>
  </AppLayout>
</template>
