<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import AppLayout from '@/layouts/AppLayout.vue'
import { api } from '@/api'

const route = useRoute()
const router = useRouter()

const id = computed(() => route.params.id as string | undefined)
const isEdit = computed(() => !!id.value && id.value !== 'new')

const name = ref('')
const location = ref('')
const description = ref('')
const loading = ref(false)
const fetchLoading = ref(false)
const error = ref('')

onMounted(async () => {
  if (isEdit.value) {
    fetchLoading.value = true
    try {
      const data = await api.get(`/api/spa/greenhouses/${id.value}`)
      name.value = data.gh?.greenhouse_name ?? ''
      location.value = data.gh?.location ?? ''
      description.value = data.gh?.description ?? ''
    } finally {
      fetchLoading.value = false
    }
  }
})

async function submit() {
  error.value = ''
  loading.value = true
  try {
    const body = { greenhouse_name: name.value, location: location.value, description: description.value }
    let result
    if (isEdit.value) {
      result = await api.put(`/api/spa/greenhouses/${id.value}`, body)
    } else {
      result = await api.post('/api/spa/greenhouses', body)
    }
    if (result?.error) {
      error.value = result.error
    } else if (result?.greenhouse_id) {
      router.push(`/greenhouses/${result.greenhouse_id}`)
    } else if (result?.ok) {
      router.push(`/greenhouses/${id.value ?? ''}`)
    }
  } catch {
    error.value = 'An error occurred'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AppLayout active-page="greenhouses">
    <div class="max-w-xl mx-auto">
      <div class="flex items-center gap-3 mb-8">
        <RouterLink to="/greenhouses" class="text-sm hover:opacity-70" style="color: var(--muted-foreground);">
          Greenhouses
        </RouterLink>
        <span style="color: var(--muted-foreground);">/</span>
        <span class="text-sm font-medium">{{ isEdit ? 'Edit' : 'New' }}</span>
      </div>

      <h1 class="text-3xl font-bold mb-8" style="font-family: Fraunces, serif;">
        {{ isEdit ? 'Edit Greenhouse' : 'New Greenhouse' }}
      </h1>

      <div v-if="fetchLoading" class="text-center py-10" style="color: var(--muted-foreground);">Loading…</div>

      <form v-else @submit.prevent="submit" class="rounded-2xl border p-6 space-y-5"
        style="background: var(--card); border-color: var(--border);">
        <div>
          <label class="block text-sm font-medium mb-1.5">Greenhouse Name <span style="color: var(--destructive);">*</span></label>
          <input v-model="name" type="text" required placeholder="North Wing"
            class="w-full px-3 py-2.5 rounded-xl border text-sm outline-none focus:ring-2"
            style="background: var(--secondary); border-color: var(--border); color: var(--foreground);" />
        </div>

        <div>
          <label class="block text-sm font-medium mb-1.5">Location <span style="color: var(--destructive);">*</span></label>
          <input v-model="location" type="text" required placeholder="Building A"
            class="w-full px-3 py-2.5 rounded-xl border text-sm outline-none focus:ring-2"
            style="background: var(--secondary); border-color: var(--border); color: var(--foreground);" />
        </div>

        <div>
          <label class="block text-sm font-medium mb-1.5">Description</label>
          <textarea v-model="description" rows="3" placeholder="Optional description…"
            class="w-full px-3 py-2.5 rounded-xl border text-sm outline-none focus:ring-2 resize-none"
            style="background: var(--secondary); border-color: var(--border); color: var(--foreground);" />
        </div>

        <div v-if="error" class="text-sm px-3 py-2 rounded-xl"
          style="background: rgba(220,38,38,0.1); color: var(--destructive);">
          {{ error }}
        </div>

        <div class="flex gap-3">
          <button type="submit" :disabled="loading"
            class="px-5 py-2.5 rounded-full font-semibold text-sm text-white hover:opacity-90 disabled:opacity-50"
            style="background: var(--primary);">
            {{ loading ? 'Saving…' : (isEdit ? 'Save Changes' : 'Create Greenhouse') }}
          </button>
          <RouterLink :to="isEdit ? `/greenhouses/${id}` : '/greenhouses'"
            class="px-5 py-2.5 rounded-full text-sm font-medium border hover:opacity-80"
            style="border-color: var(--border); color: var(--foreground);">
            Cancel
          </RouterLink>
        </div>
      </form>
    </div>
  </AppLayout>
</template>
