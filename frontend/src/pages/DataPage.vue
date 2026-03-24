<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import AppLayout from '@/layouts/AppLayout.vue'
import { api } from '@/api'

interface Row {
  recorded_at: string
  schema_name: string
  device_id: string
  greenhouse_name: string
  data: Record<string, any>
}

const allRows = ref<Row[]>([])
const loading = ref(true)
const search = ref('')
const sortCol = ref<'recorded_at' | 'schema_name' | 'device_id' | 'greenhouse_name'>('recorded_at')
const sortDir = ref<'asc' | 'desc'>('desc')
const page = ref(1)
const pageSize = ref(25)

const filterSchema = ref<Set<string>>(new Set())
const filterDevice = ref<Set<string>>(new Set())
const filterGreenhouse = ref<Set<string>>(new Set())

const openFilter = ref<string | null>(null)
const hiddenCols = ref<Set<string>>(new Set())
const showColMenu = ref(false)

async function loadData() {
  loading.value = true
  try {
    const data = await api.get('/sensor_status/data')
    allRows.value = Array.isArray(data) ? data : []
  } finally {
    loading.value = false
  }
}

onMounted(loadData)

const allSchemas = computed(() => [...new Set(allRows.value.map(r => r.schema_name).filter(Boolean))])
const allDevices = computed(() => [...new Set(allRows.value.map(r => r.device_id).filter(Boolean))])
const allGreenhouses = computed(() => [...new Set(allRows.value.map(r => r.greenhouse_name).filter(Boolean))])

const filteredRows = computed(() => {
  let rows = allRows.value
  const q = search.value.trim().toLowerCase()
  if (q) {
    rows = rows.filter(r =>
      r.schema_name?.toLowerCase().includes(q) ||
      r.device_id?.toLowerCase().includes(q) ||
      r.greenhouse_name?.toLowerCase().includes(q) ||
      JSON.stringify(r.data).toLowerCase().includes(q)
    )
  }
  if (filterSchema.value.size > 0) rows = rows.filter(r => filterSchema.value.has(r.schema_name))
  if (filterDevice.value.size > 0) rows = rows.filter(r => filterDevice.value.has(r.device_id))
  if (filterGreenhouse.value.size > 0) rows = rows.filter(r => filterGreenhouse.value.has(r.greenhouse_name))

  rows = [...rows].sort((a, b) => {
    const av = a[sortCol.value] ?? ''
    const bv = b[sortCol.value] ?? ''
    return sortDir.value === 'asc' ? av.localeCompare(bv) : bv.localeCompare(av)
  })
  return rows
})

const totalPages = computed(() => Math.max(1, Math.ceil(filteredRows.value.length / pageSize.value)))
const pagedRows = computed(() => {
  const start = (page.value - 1) * pageSize.value
  return filteredRows.value.slice(start, start + pageSize.value)
})

function setSort(col: typeof sortCol.value) {
  if (sortCol.value === col) sortDir.value = sortDir.value === 'asc' ? 'desc' : 'asc'
  else { sortCol.value = col; sortDir.value = 'asc' }
  page.value = 1
}

function toggleFilter(set: Set<string>, val: string) {
  const newSet = new Set(set)
  if (newSet.has(val)) newSet.delete(val)
  else newSet.add(val)
  return newSet
}

function clearFilters() {
  filterSchema.value = new Set()
  filterDevice.value = new Set()
  filterGreenhouse.value = new Set()
  page.value = 1
}

function toggleColVis(col: string) {
  const s = new Set(hiddenCols.value)
  if (s.has(col)) s.delete(col)
  else s.add(col)
  hiddenCols.value = s
}

const columns = ['Time', 'Schema', 'Device', 'Greenhouse', 'Data']

function fmt(ts: string) {
  return ts?.slice(0, 16).replace('T', ' ') ?? ''
}

function formatData(data: Record<string, any>) {
  if (!data) return '—'
  return Object.entries(data).map(([k, v]) => `${k}: ${v}`).join(', ')
}

function sortIcon(col: string) {
  if (sortCol.value !== col) return '↕'
  return sortDir.value === 'asc' ? '↑' : '↓'
}
</script>

<template>
  <AppLayout active-page="sensors">
    <div class="max-w-6xl mx-auto">
      <div class="flex items-center justify-between mb-8">
        <h1 class="text-3xl font-bold" style="font-family: Fraunces, serif;">Data</h1>
        <button @click="loadData" class="flex items-center gap-2 px-4 py-2 rounded-full text-sm font-medium border hover:opacity-80"
          style="border-color: var(--border); color: var(--foreground);">
          <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/></svg>
          Refresh
        </button>
      </div>

      <!-- Controls -->
      <div class="flex flex-wrap items-center gap-2 mb-4">
        <!-- Search -->
        <input v-model="search" @input="page = 1" type="text" placeholder="Search…"
          class="px-3 py-2 rounded-xl border text-sm w-48"
          style="background: var(--secondary); border-color: var(--border); color: var(--foreground);" />

        <!-- Schema filter -->
        <div class="relative">
          <button @click="openFilter = openFilter === 'schema' ? null : 'schema'"
            class="flex items-center gap-1.5 px-3 py-2 rounded-xl border text-sm hover:opacity-80"
            :style="filterSchema.size > 0 ? 'background: var(--primary); color: white; border-color: var(--primary);' : 'background: var(--secondary); border-color: var(--border); color: var(--foreground);'">
            Schema
            <span v-if="filterSchema.size > 0" class="text-xs bg-white/30 rounded-full px-1.5">{{ filterSchema.size }}</span>
          </button>
          <div v-if="openFilter === 'schema'"
            class="absolute top-full left-0 mt-1 rounded-xl border shadow-lg p-2 min-w-40 z-20"
            style="background: var(--popover); border-color: var(--border);">
            <label v-for="s in allSchemas" :key="s" class="flex items-center gap-2 px-2 py-1.5 rounded-lg hover:opacity-80 cursor-pointer text-sm">
              <input type="checkbox" :checked="filterSchema.has(s)" @change="filterSchema = toggleFilter(filterSchema, s); page = 1" class="rounded" />
              {{ s }}
            </label>
          </div>
        </div>

        <!-- Device filter -->
        <div class="relative">
          <button @click="openFilter = openFilter === 'device' ? null : 'device'"
            class="flex items-center gap-1.5 px-3 py-2 rounded-xl border text-sm hover:opacity-80"
            :style="filterDevice.size > 0 ? 'background: var(--primary); color: white; border-color: var(--primary);' : 'background: var(--secondary); border-color: var(--border); color: var(--foreground);'">
            Device
            <span v-if="filterDevice.size > 0" class="text-xs bg-white/30 rounded-full px-1.5">{{ filterDevice.size }}</span>
          </button>
          <div v-if="openFilter === 'device'"
            class="absolute top-full left-0 mt-1 rounded-xl border shadow-lg p-2 min-w-40 z-20"
            style="background: var(--popover); border-color: var(--border);">
            <label v-for="d in allDevices" :key="d" class="flex items-center gap-2 px-2 py-1.5 rounded-lg hover:opacity-80 cursor-pointer text-sm">
              <input type="checkbox" :checked="filterDevice.has(d)" @change="filterDevice = toggleFilter(filterDevice, d); page = 1" class="rounded" />
              {{ d }}
            </label>
          </div>
        </div>

        <!-- Greenhouse filter -->
        <div class="relative">
          <button @click="openFilter = openFilter === 'greenhouse' ? null : 'greenhouse'"
            class="flex items-center gap-1.5 px-3 py-2 rounded-xl border text-sm hover:opacity-80"
            :style="filterGreenhouse.size > 0 ? 'background: var(--primary); color: white; border-color: var(--primary);' : 'background: var(--secondary); border-color: var(--border); color: var(--foreground);'">
            Greenhouse
            <span v-if="filterGreenhouse.size > 0" class="text-xs bg-white/30 rounded-full px-1.5">{{ filterGreenhouse.size }}</span>
          </button>
          <div v-if="openFilter === 'greenhouse'"
            class="absolute top-full left-0 mt-1 rounded-xl border shadow-lg p-2 min-w-48 z-20"
            style="background: var(--popover); border-color: var(--border);">
            <label v-for="g in allGreenhouses" :key="g" class="flex items-center gap-2 px-2 py-1.5 rounded-lg hover:opacity-80 cursor-pointer text-sm">
              <input type="checkbox" :checked="filterGreenhouse.has(g)" @change="filterGreenhouse = toggleFilter(filterGreenhouse, g); page = 1" class="rounded" />
              {{ g }}
            </label>
          </div>
        </div>

        <button v-if="filterSchema.size > 0 || filterDevice.size > 0 || filterGreenhouse.size > 0"
          @click="clearFilters" class="text-sm px-3 py-2 rounded-xl hover:opacity-80"
          style="color: var(--muted-foreground);">
          Clear filters
        </button>

        <!-- Column visibility -->
        <div class="relative ml-auto">
          <button @click="showColMenu = !showColMenu"
            class="flex items-center gap-1.5 px-3 py-2 rounded-xl border text-sm hover:opacity-80"
            style="background: var(--secondary); border-color: var(--border); color: var(--foreground);">
            Columns ▾
          </button>
          <div v-if="showColMenu"
            class="absolute top-full right-0 mt-1 rounded-xl border shadow-lg p-2 min-w-36 z-20"
            style="background: var(--popover); border-color: var(--border);">
            <label v-for="col in columns" :key="col"
              class="flex items-center gap-2 px-2 py-1.5 rounded-lg hover:opacity-80 cursor-pointer text-sm">
              <input type="checkbox" :checked="!hiddenCols.has(col)" @change="toggleColVis(col)" class="rounded" />
              {{ col }}
            </label>
          </div>
        </div>
      </div>

      <!-- Table -->
      <div class="rounded-2xl border overflow-hidden" style="border-color: var(--border);">
        <div v-if="loading" class="text-center py-20" style="color: var(--muted-foreground);">Loading…</div>
        <table v-else class="w-full text-sm">
          <thead style="background: var(--secondary);">
            <tr>
              <th v-if="!hiddenCols.has('Time')"
                @click="setSort('recorded_at')"
                class="text-left px-4 py-3 font-medium cursor-pointer hover:opacity-70 select-none"
                style="color: var(--muted-foreground);">
                Time {{ sortIcon('recorded_at') }}
              </th>
              <th v-if="!hiddenCols.has('Schema')"
                @click="setSort('schema_name')"
                class="text-left px-4 py-3 font-medium cursor-pointer hover:opacity-70 select-none"
                style="color: var(--muted-foreground);">
                Schema {{ sortIcon('schema_name') }}
              </th>
              <th v-if="!hiddenCols.has('Device')"
                @click="setSort('device_id')"
                class="text-left px-4 py-3 font-medium cursor-pointer hover:opacity-70 select-none"
                style="color: var(--muted-foreground);">
                Device {{ sortIcon('device_id') }}
              </th>
              <th v-if="!hiddenCols.has('Greenhouse')"
                @click="setSort('greenhouse_name')"
                class="text-left px-4 py-3 font-medium cursor-pointer hover:opacity-70 select-none"
                style="color: var(--muted-foreground);">
                Greenhouse {{ sortIcon('greenhouse_name') }}
              </th>
              <th v-if="!hiddenCols.has('Data')"
                class="text-left px-4 py-3 font-medium"
                style="color: var(--muted-foreground);">
                Data
              </th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="pagedRows.length === 0">
              <td colspan="5" class="text-center py-12" style="color: var(--muted-foreground);">No data found</td>
            </tr>
            <tr v-for="(row, i) in pagedRows" :key="i" class="border-t hover:opacity-80 transition-opacity"
              style="border-color: var(--border);">
              <td v-if="!hiddenCols.has('Time')" class="px-4 py-2.5 whitespace-nowrap" style="color: var(--muted-foreground);">
                {{ fmt(row.recorded_at) }}
              </td>
              <td v-if="!hiddenCols.has('Schema')" class="px-4 py-2.5 font-medium">{{ row.schema_name }}</td>
              <td v-if="!hiddenCols.has('Device')" class="px-4 py-2.5" style="color: var(--muted-foreground);">{{ row.device_id }}</td>
              <td v-if="!hiddenCols.has('Greenhouse')" class="px-4 py-2.5">{{ row.greenhouse_name }}</td>
              <td v-if="!hiddenCols.has('Data')" class="px-4 py-2.5 max-w-xs truncate" style="color: var(--muted-foreground);">
                {{ formatData(row.data) }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Pagination -->
      <div class="flex items-center justify-between mt-4 text-sm flex-wrap gap-3">
        <div style="color: var(--muted-foreground);">
          {{ filteredRows.length }} row{{ filteredRows.length !== 1 ? 's' : '' }}
        </div>
        <div class="flex items-center gap-2">
          <label class="text-sm" style="color: var(--muted-foreground);">Rows per page:</label>
          <select v-model.number="pageSize" @change="page = 1"
            class="px-2 py-1 rounded-lg border text-sm"
            style="background: var(--secondary); border-color: var(--border); color: var(--foreground);">
            <option :value="10">10</option>
            <option :value="25">25</option>
            <option :value="50">50</option>
            <option :value="100">100</option>
          </select>
        </div>
        <div class="flex items-center gap-1">
          <button @click="page = 1" :disabled="page === 1"
            class="px-2 py-1 rounded-lg border text-xs disabled:opacity-40 hover:opacity-70"
            style="border-color: var(--border);">«</button>
          <button @click="page--" :disabled="page === 1"
            class="px-2 py-1 rounded-lg border text-xs disabled:opacity-40 hover:opacity-70"
            style="border-color: var(--border);">‹</button>
          <span class="px-3 py-1 text-sm" style="color: var(--muted-foreground);">
            {{ page }} / {{ totalPages }}
          </span>
          <button @click="page++" :disabled="page === totalPages"
            class="px-2 py-1 rounded-lg border text-xs disabled:opacity-40 hover:opacity-70"
            style="border-color: var(--border);">›</button>
          <button @click="page = totalPages" :disabled="page === totalPages"
            class="px-2 py-1 rounded-lg border text-xs disabled:opacity-40 hover:opacity-70"
            style="border-color: var(--border);">»</button>
        </div>
      </div>
    </div>
  </AppLayout>
</template>
