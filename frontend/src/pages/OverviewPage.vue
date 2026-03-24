<script setup lang="ts">
import { ref, onMounted, nextTick, watch } from 'vue'
import AppLayout from '@/layouts/AppLayout.vue'
import ConfirmModal from '@/components/ConfirmModal.vue'
import { api } from '@/api'
import Chart from 'chart.js/auto'

interface SchemaField {
  name: string
  type: string
  unit: string
}

interface SchemaItem {
  schema_id: number
  schema_name: string
  fields: SchemaField[]
}

interface Greenhouse {
  greenhouse_id: number
  greenhouse_name: string
}

interface ChartItem {
  chart_id: number
  chart_name: string
  chart_type: 'line' | 'bar' | 'gauge'
  schema_id: number
  schema_name: string
  field: string
  greenhouse_id: number | null
  greenhouse_name: string | null
  color: string
  value?: number
  unit?: string
}

const schemas = ref<SchemaItem[]>([])
const greenhouses = ref<Greenhouse[]>([])
const charts = ref<ChartItem[]>([])
const loading = ref(true)

const showAddPanel = ref(false)
const showEditPanel = ref(false)
const editingChart = ref<ChartItem | null>(null)

const form = ref({
  chart_name: '',
  chart_type: 'line',
  schema_id: '',
  field: '',
  greenhouse_id: '',
  color: '#4ade80',
})

const confirmDelete = ref(false)
const deleteTarget = ref<number | null>(null)

const schemaFields = ref<SchemaField[]>([])
const editSchemaFields = ref<SchemaField[]>([])

const chartRefs = ref<Record<number, HTMLCanvasElement>>({})
const chartInstances = ref<Record<number, Chart>>({})

function setChartRef(chartId: number, el: HTMLCanvasElement | null) {
  if (el) chartRefs.value[chartId] = el
}

watch(() => form.value.schema_id, (val) => {
  const s = schemas.value.find(s => s.schema_id === Number(val))
  schemaFields.value = s?.fields ?? []
  form.value.field = ''
})

const editForm = ref({
  chart_name: '',
  chart_type: 'line',
  schema_id: '',
  field: '',
  greenhouse_id: '',
  color: '#4ade80',
})

watch(() => editForm.value.schema_id, (val) => {
  const s = schemas.value.find(s => s.schema_id === Number(val))
  editSchemaFields.value = s?.fields ?? []
})

onMounted(async () => {
  const data = await api.get('/api/spa/overview')
  schemas.value = data.schemas ?? []
  greenhouses.value = data.greenhouses ?? []
  charts.value = data.charts ?? []
  loading.value = false
  await nextTick()
  for (const c of charts.value) {
    if (c.chart_type !== 'gauge') await loadChart(c)
  }
})

async function loadChart(c: ChartItem) {
  const params = new URLSearchParams({
    field: c.field,
    schema_id: String(c.schema_id),
    limit: '150',
  })
  if (c.greenhouse_id) params.set('greenhouse_id', String(c.greenhouse_id))
  const raw = await api.get(`/api/chart-data?${params}`)
  const labels: string[] = raw.map((r: any) => r.recorded_at?.slice(0, 16).replace('T', ' ') ?? '')
  const values: number[] = raw.map((r: any) => r.value)

  if (c.chart_type === 'gauge') {
    const last = values[values.length - 1]
    c.value = last
    return
  }

  await nextTick()
  const canvas = chartRefs.value[c.chart_id]
  if (!canvas) return

  if (chartInstances.value[c.chart_id]) {
    chartInstances.value[c.chart_id].destroy()
  }

  chartInstances.value[c.chart_id] = new Chart(canvas, {
    type: c.chart_type as 'line' | 'bar',
    data: {
      labels,
      datasets: [{
        label: c.field,
        data: values,
        borderColor: c.color,
        backgroundColor: c.color + '33',
        fill: true,
        tension: 0.4,
        pointRadius: 2,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { display: false },
        y: { display: true, grid: { color: 'rgba(0,0,0,0.05)' } },
      },
    },
  })
}

async function submitAdd() {
  const body = {
    chart_name: form.value.chart_name,
    chart_type: form.value.chart_type,
    schema_id: Number(form.value.schema_id),
    field: form.value.field,
    greenhouse_id: form.value.greenhouse_id ? Number(form.value.greenhouse_id) : null,
    color: form.value.color,
  }
  const result = await api.post('/api/spa/charts', body)
  if (result?.chart_id) {
    charts.value.push(result)
    showAddPanel.value = false
    form.value = { chart_name: '', chart_type: 'line', schema_id: '', field: '', greenhouse_id: '', color: '#4ade80' }
    await nextTick()
    if (result.chart_type !== 'gauge') await loadChart(result)
  }
}

function openEdit(c: ChartItem) {
  editingChart.value = c
  editForm.value = {
    chart_name: c.chart_name,
    chart_type: c.chart_type,
    schema_id: String(c.schema_id),
    field: c.field,
    greenhouse_id: c.greenhouse_id ? String(c.greenhouse_id) : '',
    color: c.color,
  }
  const s = schemas.value.find(s => s.schema_id === c.schema_id)
  editSchemaFields.value = s?.fields ?? []
  showEditPanel.value = true
  showAddPanel.value = false
}

async function submitEdit() {
  if (!editingChart.value) return
  const body = {
    chart_name: editForm.value.chart_name,
    chart_type: editForm.value.chart_type,
    schema_id: Number(editForm.value.schema_id),
    field: editForm.value.field,
    greenhouse_id: editForm.value.greenhouse_id ? Number(editForm.value.greenhouse_id) : null,
    color: editForm.value.color,
  }
  const result = await api.put(`/api/spa/charts/${editingChart.value.chart_id}`, body)
  if (result?.chart_id) {
    const idx = charts.value.findIndex(c => c.chart_id === result.chart_id)
    if (idx !== -1) {
      charts.value[idx] = result
      if (chartInstances.value[result.chart_id]) {
        chartInstances.value[result.chart_id].destroy()
        delete chartInstances.value[result.chart_id]
      }
      await nextTick()
      if (result.chart_type !== 'gauge') await loadChart(result)
    }
    showEditPanel.value = false
    editingChart.value = null
  }
}

function askDelete(id: number) {
  deleteTarget.value = id
  confirmDelete.value = true
}

async function doDelete() {
  if (!deleteTarget.value) return
  await api.del(`/api/spa/charts/${deleteTarget.value}`)
  if (chartInstances.value[deleteTarget.value]) {
    chartInstances.value[deleteTarget.value].destroy()
    delete chartInstances.value[deleteTarget.value]
  }
  charts.value = charts.value.filter(c => c.chart_id !== deleteTarget.value)
  confirmDelete.value = false
  deleteTarget.value = null
}
</script>

<template>
  <AppLayout active-page="overview">
    <div class="max-w-5xl mx-auto">
      <div class="flex items-center justify-between mb-8">
        <h1 class="text-3xl font-bold" style="font-family: Fraunces, serif;">Overview</h1>
        <button @click="showAddPanel = !showAddPanel; showEditPanel = false"
          class="flex items-center gap-2 px-4 py-2 rounded-full text-sm font-medium text-white hover:opacity-90 transition-opacity"
          style="background: var(--primary);">
          <span>+</span> Add Chart
        </button>
      </div>

      <!-- Add Chart Panel -->
      <div v-if="showAddPanel" class="rounded-2xl border p-6 mb-6" style="background: var(--card); border-color: var(--border);">
        <h2 class="font-bold text-lg mb-4" style="font-family: Fraunces, serif;">Add Chart</h2>
        <div class="grid md:grid-cols-2 gap-4">
          <div>
            <label class="block text-sm font-medium mb-1.5">Chart Name</label>
            <input v-model="form.chart_name" type="text" placeholder="My Chart"
              class="w-full px-3 py-2 rounded-xl border text-sm"
              style="background: var(--secondary); border-color: var(--border); color: var(--foreground);" />
          </div>
          <div>
            <label class="block text-sm font-medium mb-1.5">Chart Type</label>
            <select v-model="form.chart_type" class="w-full px-3 py-2 rounded-xl border text-sm"
              style="background: var(--secondary); border-color: var(--border); color: var(--foreground);">
              <option value="line">Line</option>
              <option value="bar">Bar</option>
              <option value="gauge">Gauge (latest value)</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium mb-1.5">Schema</label>
            <select v-model="form.schema_id" class="w-full px-3 py-2 rounded-xl border text-sm"
              style="background: var(--secondary); border-color: var(--border); color: var(--foreground);">
              <option value="">Select schema…</option>
              <option v-for="s in schemas" :key="s.schema_id" :value="s.schema_id">{{ s.schema_name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium mb-1.5">Field</label>
            <select v-model="form.field" class="w-full px-3 py-2 rounded-xl border text-sm"
              style="background: var(--secondary); border-color: var(--border); color: var(--foreground);">
              <option value="">Select field…</option>
              <option v-for="f in schemaFields" :key="f.name" :value="f.name">{{ f.name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium mb-1.5">Greenhouse (optional)</label>
            <select v-model="form.greenhouse_id" class="w-full px-3 py-2 rounded-xl border text-sm"
              style="background: var(--secondary); border-color: var(--border); color: var(--foreground);">
              <option value="">All greenhouses</option>
              <option v-for="g in greenhouses" :key="g.greenhouse_id" :value="g.greenhouse_id">{{ g.greenhouse_name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium mb-1.5">Color</label>
            <input v-model="form.color" type="color" class="h-10 w-full rounded-xl border cursor-pointer"
              style="border-color: var(--border);" />
          </div>
        </div>
        <div class="flex gap-3 mt-5">
          <button @click="submitAdd"
            class="px-5 py-2 rounded-full text-sm font-medium text-white hover:opacity-90"
            style="background: var(--primary);">
            Save Chart
          </button>
          <button @click="showAddPanel = false"
            class="px-5 py-2 rounded-full text-sm font-medium border hover:opacity-80"
            style="border-color: var(--border); color: var(--foreground);">
            Cancel
          </button>
        </div>
      </div>

      <!-- Edit Chart Panel -->
      <div v-if="showEditPanel" class="rounded-2xl border p-6 mb-6" style="background: var(--card); border-color: var(--border);">
        <h2 class="font-bold text-lg mb-4" style="font-family: Fraunces, serif;">Edit Chart</h2>
        <div class="grid md:grid-cols-2 gap-4">
          <div>
            <label class="block text-sm font-medium mb-1.5">Chart Name</label>
            <input v-model="editForm.chart_name" type="text"
              class="w-full px-3 py-2 rounded-xl border text-sm"
              style="background: var(--secondary); border-color: var(--border); color: var(--foreground);" />
          </div>
          <div>
            <label class="block text-sm font-medium mb-1.5">Chart Type</label>
            <select v-model="editForm.chart_type" class="w-full px-3 py-2 rounded-xl border text-sm"
              style="background: var(--secondary); border-color: var(--border); color: var(--foreground);">
              <option value="line">Line</option>
              <option value="bar">Bar</option>
              <option value="gauge">Gauge (latest value)</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium mb-1.5">Schema</label>
            <select v-model="editForm.schema_id" class="w-full px-3 py-2 rounded-xl border text-sm"
              style="background: var(--secondary); border-color: var(--border); color: var(--foreground);">
              <option v-for="s in schemas" :key="s.schema_id" :value="s.schema_id">{{ s.schema_name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium mb-1.5">Field</label>
            <select v-model="editForm.field" class="w-full px-3 py-2 rounded-xl border text-sm"
              style="background: var(--secondary); border-color: var(--border); color: var(--foreground);">
              <option v-for="f in editSchemaFields" :key="f.name" :value="f.name">{{ f.name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium mb-1.5">Greenhouse (optional)</label>
            <select v-model="editForm.greenhouse_id" class="w-full px-3 py-2 rounded-xl border text-sm"
              style="background: var(--secondary); border-color: var(--border); color: var(--foreground);">
              <option value="">All greenhouses</option>
              <option v-for="g in greenhouses" :key="g.greenhouse_id" :value="g.greenhouse_id">{{ g.greenhouse_name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium mb-1.5">Color</label>
            <input v-model="editForm.color" type="color" class="h-10 w-full rounded-xl border cursor-pointer"
              style="border-color: var(--border);" />
          </div>
        </div>
        <div class="flex gap-3 mt-5">
          <button @click="submitEdit"
            class="px-5 py-2 rounded-full text-sm font-medium text-white hover:opacity-90"
            style="background: var(--primary);">
            Save Changes
          </button>
          <button @click="showEditPanel = false"
            class="px-5 py-2 rounded-full text-sm font-medium border hover:opacity-80"
            style="border-color: var(--border); color: var(--foreground);">
            Cancel
          </button>
        </div>
      </div>

      <!-- Charts grid -->
      <div v-if="loading" class="text-center py-20" style="color: var(--muted-foreground);">Loading…</div>

      <div v-else-if="charts.length === 0" class="text-center py-20" style="color: var(--muted-foreground);">
        <div class="text-5xl mb-4">📈</div>
        <p class="font-medium">No charts yet. Add your first chart above.</p>
      </div>

      <div v-else class="grid md:grid-cols-2 gap-6">
        <div v-for="c in charts" :key="c.chart_id"
          class="rounded-2xl border p-5" style="background: var(--card); border-color: var(--border);">
          <div class="flex items-center justify-between mb-3">
            <div>
              <div class="font-semibold text-sm">{{ c.chart_name }}</div>
              <div class="text-xs" style="color: var(--muted-foreground);">
                {{ c.schema_name }} · {{ c.field }}
                <span v-if="c.greenhouse_name"> · {{ c.greenhouse_name }}</span>
              </div>
            </div>
            <div class="flex gap-1.5">
              <button @click="openEdit(c)"
                class="px-2.5 py-1 rounded-lg text-xs border hover:opacity-80"
                style="border-color: var(--border); color: var(--foreground);">
                Edit
              </button>
              <button @click="askDelete(c.chart_id)"
                class="px-2.5 py-1 rounded-lg text-xs border hover:opacity-80"
                style="border-color: rgba(220,38,38,0.3); color: var(--destructive);">
                Delete
              </button>
            </div>
          </div>

          <!-- Gauge -->
          <div v-if="c.chart_type === 'gauge'" class="text-center py-4">
            <div class="text-5xl font-bold" :style="`color: ${c.color}`">
              {{ c.value ?? '—' }}
            </div>
            <div class="text-sm mt-1" style="color: var(--muted-foreground);">{{ c.field }}</div>
          </div>

          <!-- Canvas chart -->
          <div v-else class="h-48 relative">
            <canvas :ref="(el) => setChartRef(c.chart_id, el as HTMLCanvasElement)" />
          </div>
        </div>
      </div>
    </div>

    <ConfirmModal
      :show="confirmDelete"
      title="Delete chart?"
      message="This will permanently remove the chart. This action cannot be undone."
      confirm-label="Delete"
      @confirm="doDelete"
      @cancel="confirmDelete = false"
    />
  </AppLayout>
</template>
