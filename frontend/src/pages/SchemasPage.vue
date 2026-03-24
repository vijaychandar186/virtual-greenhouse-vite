<script setup lang="ts">
import { ref, onMounted } from 'vue'
import AppLayout from '@/layouts/AppLayout.vue'
import ConfirmModal from '@/components/ConfirmModal.vue'
import { api } from '@/api'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()

const TEMPLATES = [
  { id: 'climate', name: 'Climate Monitor', description: 'Air temperature, humidity, CO₂, light and pressure.', icon: '🌡️', fields: [{ name: 'temperature_c', type: 'number', unit: '°C' }, { name: 'humidity_pct', type: 'number', unit: '%' }, { name: 'co2_ppm', type: 'number', unit: 'ppm' }, { name: 'light_lux', type: 'number', unit: 'lux' }, { name: 'pressure_hpa', type: 'number', unit: 'hPa' }] },
  { id: 'hydroponics', name: 'Hydroponics', description: 'pH, EC, water temperature, dissolved oxygen and level.', icon: '💧', fields: [{ name: 'ph', type: 'number', unit: '' }, { name: 'ec_ms_cm', type: 'number', unit: 'mS/cm' }, { name: 'water_temp_c', type: 'number', unit: '°C' }, { name: 'dissolved_o2_ppm', type: 'number', unit: 'ppm' }, { name: 'water_level_cm', type: 'number', unit: 'cm' }] },
  { id: 'soil', name: 'Soil Monitoring', description: 'Soil moisture, temperature, pH and electrical conductivity.', icon: '🌱', fields: [{ name: 'soil_moisture_pct', type: 'number', unit: '%' }, { name: 'soil_temp_c', type: 'number', unit: '°C' }, { name: 'soil_ph', type: 'number', unit: '' }, { name: 'soil_ec_ds_m', type: 'number', unit: 'dS/m' }] },
  { id: 'energy', name: 'Energy Monitor', description: 'Voltage, current, power draw and cumulative energy.', icon: '⚡', fields: [{ name: 'voltage_v', type: 'number', unit: 'V' }, { name: 'current_a', type: 'number', unit: 'A' }, { name: 'power_w', type: 'number', unit: 'W' }, { name: 'energy_kwh', type: 'number', unit: 'kWh' }, { name: 'power_factor', type: 'number', unit: '' }] },
  { id: 'irrigation', name: 'Irrigation', description: 'Flow rate, line pressure, valve state and tank level.', icon: '🚿', fields: [{ name: 'flow_rate_lpm', type: 'number', unit: 'L/min' }, { name: 'pressure_hpa', type: 'number', unit: 'hPa' }, { name: 'valve_open', type: 'boolean', unit: '' }, { name: 'tank_level_pct', type: 'number', unit: '%' }] },
  { id: 'weather', name: 'Weather Station', description: 'Outdoor temperature, humidity, wind, rain and UV index.', icon: '🌤️', fields: [{ name: 'temperature_c', type: 'number', unit: '°C' }, { name: 'humidity_pct', type: 'number', unit: '%' }, { name: 'wind_speed_ms', type: 'number', unit: 'm/s' }, { name: 'rain_mm', type: 'number', unit: 'mm' }, { name: 'uv_index', type: 'number', unit: '' }, { name: 'solar_rad_wm2', type: 'number', unit: 'W/m²' }] },
  { id: 'co2_enrichment', name: 'CO₂ Enrichment', description: 'CO₂ injection monitoring with flow and tank pressure.', icon: '🫧', fields: [{ name: 'co2_ppm', type: 'number', unit: 'ppm' }, { name: 'setpoint_ppm', type: 'number', unit: 'ppm' }, { name: 'injection_active', type: 'boolean', unit: '' }, { name: 'tank_pressure_bar', type: 'number', unit: 'bar' }, { name: 'flow_lpm', type: 'number', unit: 'L/min' }] },
  { id: 'custom', name: 'Custom', description: 'Define your own fields from scratch.', icon: '✏️', fields: [], isCustom: true },
]

interface Field { name: string; type: string; unit: string }
interface Schema {
  schema_id: number
  schema_name: string
  description: string
  fields: Field[]
  created_at: string
  field_count: number
}

const schemas = ref<Schema[]>([])
const loading = ref(true)
const showPanel = ref(false)
const editingSchema = ref<Schema | null>(null)
const selectedTemplate = ref('')
const expandedApiId = ref<number | null>(null)

const form = ref({
  schema_name: '',
  description: '',
  fields: [] as Field[],
})

const confirmDelete = ref(false)
const deleteTarget = ref<number | null>(null)

onMounted(async () => {
  try {
    const data = await api.get('/api/spa/schemas')
    schemas.value = Array.isArray(data) ? data : []
  } finally {
    loading.value = false
  }
})

function selectTemplate(tpl: typeof TEMPLATES[0]) {
  selectedTemplate.value = tpl.id
  form.value.schema_name = (tpl as any).isCustom ? '' : tpl.name
  form.value.description = (tpl as any).isCustom ? '' : tpl.description
  form.value.fields = tpl.fields.map(f => ({ ...f }))
  showPanel.value = true
  editingSchema.value = null
}

function addField() {
  form.value.fields.push({ name: '', type: 'number', unit: '' })
}

function removeField(i: number) {
  form.value.fields.splice(i, 1)
}

function moveFieldUp(i: number) {
  if (i === 0) return
  const arr = form.value.fields
  ;[arr[i - 1], arr[i]] = [arr[i], arr[i - 1]]
}

async function submitSchema() {
  const body = {
    schema_name: form.value.schema_name,
    description: form.value.description,
    fields: form.value.fields,
  }
  let result
  if (editingSchema.value) {
    result = await api.put(`/api/spa/schemas/${editingSchema.value.schema_id}`, body)
  } else {
    result = await api.post('/api/spa/schemas', body)
  }
  if (result?.schema_id) {
    const data = await api.get('/api/spa/schemas')
    schemas.value = Array.isArray(data) ? data : []
    showPanel.value = false
    editingSchema.value = null
    selectedTemplate.value = ''
    form.value = { schema_name: '', description: '', fields: [] }
  }
}

function openEdit(s: Schema) {
  editingSchema.value = s
  form.value = {
    schema_name: s.schema_name,
    description: s.description,
    fields: s.fields.map(f => ({ ...f })),
  }
  selectedTemplate.value = ''
  showPanel.value = true
}

function askDelete(id: number) {
  deleteTarget.value = id
  confirmDelete.value = true
}

async function doDelete() {
  if (!deleteTarget.value) return
  await api.del(`/api/spa/schemas/${deleteTarget.value}`)
  schemas.value = schemas.value.filter(s => s.schema_id !== deleteTarget.value)
  confirmDelete.value = false
  deleteTarget.value = null
}

function fmt(ts: string) {
  return ts?.slice(0, 10) ?? ''
}

function curlSnippet(s: Schema) {
  const exData: Record<string, any> = {}
  for (const f of s.fields) {
    exData[f.name] = f.type === 'boolean' ? true : f.type === 'number' ? 0 : 'value'
  }
  return `curl -X POST /api/data \\
  -H "X-API-Key: ${auth.user?.api_key ?? 'YOUR_API_KEY'}" \\
  -H "Content-Type: application/json" \\
  -d '{
    "greenhouse": "your-greenhouse",
    "schema": "${s.schema_name}",
    "device": "sensor-01",
    "data": ${JSON.stringify(exData, null, 4)}
  }'`
}
</script>

<template>
  <AppLayout active-page="schemas">
    <div class="max-w-4xl mx-auto">
      <!-- Header -->
      <div class="mb-8">
        <h1 class="text-3xl font-bold" style="font-family: Fraunces, serif;">Sensor Templates</h1>
        <p class="text-sm mt-2" style="color: var(--muted-foreground);">
          Define the data structure your sensors will send. Pick a template or build your own.
        </p>
      </div>

      <!-- Template picker grid -->
      <div class="grid grid-cols-2 md:grid-cols-4 gap-3 mb-8">
        <button v-for="tpl in TEMPLATES" :key="tpl.id"
          @click="selectTemplate(tpl)"
          :class="['rounded-2xl border p-4 text-left hover:opacity-80 transition-all', selectedTemplate === tpl.id && showPanel ? 'ring-2' : '']"
          :style="selectedTemplate === tpl.id && showPanel ? 'border-color: var(--primary); background: var(--secondary);' : 'border-color: var(--border); background: var(--card);'">
          <div class="text-2xl mb-2">{{ tpl.icon }}</div>
          <div class="font-semibold text-sm" style="color: var(--foreground);">{{ tpl.name }}</div>
          <div class="text-xs mt-1 line-clamp-2" style="color: var(--muted-foreground);">{{ tpl.description }}</div>
        </button>
      </div>

      <!-- Create/Edit panel -->
      <div v-if="showPanel" class="rounded-2xl border p-6 mb-8" style="background: var(--card); border-color: var(--border);">
        <h2 class="font-bold text-lg mb-4" style="font-family: Fraunces, serif;">
          {{ editingSchema ? 'Edit Schema' : 'Create Schema' }}
        </h2>
        <div class="space-y-4">
          <div class="grid md:grid-cols-2 gap-4">
            <div>
              <label class="block text-sm font-medium mb-1.5">Schema Name</label>
              <input v-model="form.schema_name" type="text" placeholder="Climate Monitor"
                class="w-full px-3 py-2.5 rounded-xl border text-sm"
                style="background: var(--secondary); border-color: var(--border); color: var(--foreground);" />
            </div>
            <div>
              <label class="block text-sm font-medium mb-1.5">Description</label>
              <input v-model="form.description" type="text" placeholder="Optional description"
                class="w-full px-3 py-2.5 rounded-xl border text-sm"
                style="background: var(--secondary); border-color: var(--border); color: var(--foreground);" />
            </div>
          </div>

          <div>
            <div class="flex items-center justify-between mb-2">
              <label class="text-sm font-medium">Fields</label>
              <button @click="addField" class="text-xs px-3 py-1.5 rounded-lg border hover:opacity-80"
                style="border-color: var(--border); color: var(--primary);">
                + Add Field
              </button>
            </div>
            <div class="space-y-2">
              <div v-for="(field, i) in form.fields" :key="i"
                class="flex gap-2 items-center">
                <button @click="moveFieldUp(i)" :disabled="i === 0"
                  class="p-1.5 rounded-lg hover:opacity-70 disabled:opacity-30 border"
                  style="border-color: var(--border);">
                  <svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="18 15 12 9 6 15"/></svg>
                </button>
                <input v-model="field.name" type="text" placeholder="field_name"
                  class="flex-1 px-3 py-2 rounded-xl border text-sm"
                  style="background: var(--secondary); border-color: var(--border); color: var(--foreground);" />
                <input v-model="field.unit" type="text" placeholder="unit"
                  class="w-20 px-3 py-2 rounded-xl border text-sm"
                  style="background: var(--secondary); border-color: var(--border); color: var(--foreground);" />
                <select v-model="field.type" class="px-2 py-2 rounded-xl border text-sm"
                  style="background: var(--secondary); border-color: var(--border); color: var(--foreground);">
                  <option value="number">number</option>
                  <option value="boolean">boolean</option>
                  <option value="text">text</option>
                </select>
                <button @click="removeField(i)" class="p-1.5 rounded-lg hover:opacity-70"
                  style="color: var(--destructive);">
                  <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                </button>
              </div>
              <div v-if="form.fields.length === 0" class="text-sm py-4 text-center rounded-xl"
                style="background: var(--muted); color: var(--muted-foreground);">
                No fields yet. Click "+ Add Field" to add one.
              </div>
            </div>
          </div>

          <div class="flex gap-3">
            <button @click="submitSchema"
              class="px-5 py-2.5 rounded-full text-sm font-medium text-white hover:opacity-90"
              style="background: var(--primary);">
              {{ editingSchema ? 'Save Changes' : 'Save Schema' }}
            </button>
            <button @click="showPanel = false; editingSchema = null; selectedTemplate = ''"
              class="px-5 py-2.5 rounded-full text-sm font-medium border hover:opacity-80"
              style="border-color: var(--border); color: var(--foreground);">
              Cancel
            </button>
          </div>
        </div>
      </div>

      <!-- Saved schemas list -->
      <div>
        <h2 class="text-xl font-bold mb-4" style="font-family: Fraunces, serif;">Saved Schemas</h2>

        <div v-if="loading" class="text-center py-10" style="color: var(--muted-foreground);">Loading…</div>

        <div v-else-if="schemas.length === 0" class="text-center py-12 rounded-2xl border"
          style="border-color: var(--border); color: var(--muted-foreground);">
          No schemas yet. Pick a template above to get started.
        </div>

        <div class="space-y-4">
          <div v-for="s in schemas" :key="s.schema_id"
            class="rounded-2xl border p-5" style="background: var(--card); border-color: var(--border);">
            <div class="flex items-start justify-between gap-4">
              <div class="flex-1 min-w-0">
                <div class="flex items-center gap-2 flex-wrap">
                  <span class="font-bold" style="font-family: Fraunces, serif;">{{ s.schema_name }}</span>
                  <span class="text-xs px-2 py-0.5 rounded-full"
                    style="background: var(--secondary); color: var(--secondary-foreground);">
                    {{ s.field_count ?? s.fields?.length ?? 0 }} field{{ (s.field_count ?? s.fields?.length ?? 0) !== 1 ? 's' : '' }}
                  </span>
                </div>
                <div v-if="s.description" class="text-sm mt-1" style="color: var(--muted-foreground);">{{ s.description }}</div>
                <div class="flex flex-wrap gap-1.5 mt-2">
                  <span v-for="f in s.fields" :key="f.name"
                    class="text-xs px-2 py-0.5 rounded-full"
                    style="background: var(--muted); color: var(--muted-foreground);">
                    {{ f.name }}<span v-if="f.unit"> ({{ f.unit }})</span>
                  </span>
                </div>
                <div class="text-xs mt-2" style="color: var(--muted-foreground);">Created {{ fmt(s.created_at) }}</div>
              </div>
              <div class="flex gap-2 shrink-0">
                <button @click="openEdit(s)"
                  class="px-3 py-1.5 rounded-xl text-xs border hover:opacity-80"
                  style="border-color: var(--border); color: var(--foreground);">
                  Edit
                </button>
                <button @click="askDelete(s.schema_id)"
                  class="px-3 py-1.5 rounded-xl text-xs border hover:opacity-80"
                  style="border-color: rgba(220,38,38,0.3); color: var(--destructive);">
                  Delete
                </button>
              </div>
            </div>

            <!-- API example collapsible -->
            <div class="mt-3">
              <button @click="expandedApiId = expandedApiId === s.schema_id ? null : s.schema_id"
                class="text-xs hover:opacity-70" style="color: var(--primary);">
                {{ expandedApiId === s.schema_id ? '▲ Hide' : '▼ Show' }} API example
              </button>
              <div v-if="expandedApiId === s.schema_id" class="mt-2">
                <pre class="rounded-xl p-3 text-xs overflow-x-auto code-block"
                  style="background: var(--muted); color: var(--foreground); font-family: ui-monospace, monospace;">{{ curlSnippet(s) }}</pre>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <ConfirmModal
      :show="confirmDelete"
      title="Delete schema?"
      message="This will permanently delete the schema. Existing readings will be preserved."
      confirm-label="Delete"
      @confirm="doDelete"
      @cancel="confirmDelete = false"
    />
  </AppLayout>
</template>
