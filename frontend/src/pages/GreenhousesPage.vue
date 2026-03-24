<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { RouterLink } from 'vue-router'
import AppLayout from '@/layouts/AppLayout.vue'
import ConfirmModal from '@/components/ConfirmModal.vue'
import { api } from '@/api'

interface Greenhouse {
  greenhouse_id: number
  greenhouse_name: string
  location: string
  description: string
  sensor_count: number
  reading_count: number
  devices: string[]
  latest: { schema_name: string; recorded_at: string; data: Record<string, any>; device_id: string } | null
}

const greenhouses = ref<Greenhouse[]>([])
const loading = ref(true)
const confirmDelete = ref(false)
const deleteTarget = ref<number | null>(null)

onMounted(async () => {
  try {
    const data = await api.get('/api/spa/greenhouses')
    greenhouses.value = data ?? []
  } finally {
    loading.value = false
  }
})

function askDelete(id: number) {
  deleteTarget.value = id
  confirmDelete.value = true
}

async function doDelete() {
  if (!deleteTarget.value) return
  await api.del(`/api/spa/greenhouses/${deleteTarget.value}`)
  greenhouses.value = greenhouses.value.filter(g => g.greenhouse_id !== deleteTarget.value)
  confirmDelete.value = false
  deleteTarget.value = null
}

function fmt(ts: string) {
  return ts?.slice(0, 16).replace('T', ' ') ?? ''
}
</script>

<template>
  <AppLayout active-page="greenhouses">
    <div class="max-w-5xl mx-auto">
      <div class="flex items-center justify-between mb-8">
        <h1 class="text-3xl font-bold" style="font-family: Fraunces, serif;">Greenhouses</h1>
        <RouterLink to="/greenhouses/new"
          class="flex items-center gap-2 px-4 py-2 rounded-full text-sm font-medium text-white hover:opacity-90"
          style="background: var(--primary);">
          + New Greenhouse
        </RouterLink>
      </div>

      <div v-if="loading" class="text-center py-20" style="color: var(--muted-foreground);">Loading…</div>

      <div v-else-if="greenhouses.length === 0" class="text-center py-20" style="color: var(--muted-foreground);">
        <div class="text-5xl mb-4">🏡</div>
        <p class="font-medium mb-4">No greenhouses yet.</p>
        <RouterLink to="/greenhouses/new"
          class="px-5 py-2.5 rounded-full text-sm font-medium text-white hover:opacity-90"
          style="background: var(--primary);">
          + Create your first greenhouse
        </RouterLink>
      </div>

      <div v-else class="grid gap-4">
        <div v-for="gh in greenhouses" :key="gh.greenhouse_id"
          class="rounded-2xl border p-6" style="background: var(--card); border-color: var(--border);">
          <div class="flex items-start justify-between gap-4 mb-4">
            <div class="flex-1 min-w-0">
              <div class="flex items-center gap-3 flex-wrap">
                <RouterLink :to="`/greenhouses/${gh.greenhouse_id}`"
                  class="font-bold text-lg hover:opacity-70 transition-opacity" style="font-family: Fraunces, serif;">
                  {{ gh.greenhouse_name }}
                </RouterLink>
                <span class="text-xs px-2 py-0.5 rounded-full" style="background: var(--secondary); color: var(--secondary-foreground);">
                  {{ gh.sensor_count }} sensor{{ gh.sensor_count !== 1 ? 's' : '' }}
                </span>
                <span class="text-xs px-2 py-0.5 rounded-full" style="background: var(--muted); color: var(--muted-foreground);">
                  {{ gh.reading_count }} readings
                </span>
              </div>
              <div v-if="gh.location" class="text-sm mt-1" style="color: var(--muted-foreground);">
                📍 {{ gh.location }}
              </div>
              <div v-if="gh.description" class="text-sm mt-1" style="color: var(--muted-foreground);">
                {{ gh.description }}
              </div>
            </div>
          </div>

          <!-- Latest reading -->
          <div v-if="gh.latest" class="mb-4">
            <div class="text-xs font-medium mb-2" style="color: var(--muted-foreground);">
              Latest — {{ gh.latest.schema_name }} · {{ fmt(gh.latest.recorded_at) }}
            </div>
            <div class="grid grid-cols-3 md:grid-cols-4 gap-2">
              <div v-for="(val, key) in Object.fromEntries(Object.entries(gh.latest.data).slice(0,4))"
                :key="key" class="rounded-xl px-3 py-2" style="background: var(--secondary);">
                <div class="font-semibold text-sm" style="color: var(--primary);">{{ val }}</div>
                <div class="text-xs truncate" style="color: var(--muted-foreground);">{{ key }}</div>
              </div>
            </div>
          </div>

          <!-- Devices -->
          <div v-if="gh.devices?.length" class="flex flex-wrap gap-1.5 mb-4">
            <span v-for="d in gh.devices" :key="d"
              class="text-xs px-2 py-0.5 rounded-full border"
              style="border-color: var(--border); color: var(--muted-foreground);">
              {{ d }}
            </span>
          </div>

          <!-- Actions -->
          <div class="flex flex-wrap gap-2">
            <RouterLink :to="`/greenhouses/${gh.greenhouse_id}`"
              class="px-3 py-1.5 rounded-xl text-xs font-medium border hover:opacity-80"
              style="border-color: var(--border); color: var(--foreground);">
              Manage
            </RouterLink>
            <RouterLink :to="`/greenhouses/${gh.greenhouse_id}/edit`"
              class="px-3 py-1.5 rounded-xl text-xs font-medium border hover:opacity-80"
              style="border-color: var(--border); color: var(--foreground);">
              Edit
            </RouterLink>
            <RouterLink to="/data"
              class="px-3 py-1.5 rounded-xl text-xs font-medium border hover:opacity-80"
              style="border-color: var(--border); color: var(--foreground);">
              View Data
            </RouterLink>
            <RouterLink to="/overview"
              class="px-3 py-1.5 rounded-xl text-xs font-medium border hover:opacity-80"
              style="border-color: var(--border); color: var(--foreground);">
              Charts
            </RouterLink>
            <button @click="askDelete(gh.greenhouse_id)"
              class="px-3 py-1.5 rounded-xl text-xs font-medium border hover:opacity-80"
              style="border-color: rgba(220,38,38,0.3); color: var(--destructive);">
              Delete
            </button>
          </div>
        </div>
      </div>
    </div>

    <ConfirmModal
      :show="confirmDelete"
      title="Delete greenhouse?"
      message="This will permanently delete the greenhouse and all its data. This action cannot be undone."
      confirm-label="Delete"
      @confirm="doDelete"
      @cancel="confirmDelete = false"
    />
  </AppLayout>
</template>
