<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import AppLayout from '@/layouts/AppLayout.vue'
import ConfirmModal from '@/components/ConfirmModal.vue'
import { api } from '@/api'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const id = computed(() => route.params.id as string)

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
interface Sensor { schema_id: number; schema_name: string; description: string; field_count: number; fields: Field[] }
interface Reading { recorded_at: string; schema_name: string; device_id: string; data: Record<string, any> }
interface GH { greenhouse_id: number; greenhouse_name: string; location: string; description: string }

const gh = ref<GH | null>(null)
const sensors = ref<Sensor[]>([])
const devices = ref<string[]>([])
const recentReadings = ref<Reading[]>([])
const loading = ref(true)

const showAddPanel = ref(false)
const editingSensor = ref<Sensor | null>(null)
const selectedTemplate = ref('')
const sensorForm = ref({ schema_name: '', description: '', fields: [] as Field[] })

const confirmDeleteGH = ref(false)
const confirmDeleteSensor = ref(false)
const deleteSensorTarget = ref<number | null>(null)
const expandedApiId = ref<number | null>(null)

onMounted(async () => {
  try {
    const data = await api.get(`/api/spa/greenhouses/${id.value}`)
    gh.value = data.gh
    sensors.value = data.sensors ?? []
    devices.value = data.devices ?? []
    recentReadings.value = data.recent_readings ?? []
  } finally {
    loading.value = false
  }
})

function selectTemplate(tpl: typeof TEMPLATES[0]) {
  selectedTemplate.value = tpl.id
  sensorForm.value.schema_name = tpl.isCustom ? '' : tpl.name
  sensorForm.value.description = tpl.isCustom ? '' : tpl.description
  sensorForm.value.fields = tpl.fields.map(f => ({ ...f }))
}

function addField() {
  sensorForm.value.fields.push({ name: '', type: 'number', unit: '' })
}

function removeField(i: number) {
  sensorForm.value.fields.splice(i, 1)
}

function moveFieldUp(i: number) {
  if (i === 0) return
  const arr = sensorForm.value.fields
  ;[arr[i - 1], arr[i]] = [arr[i], arr[i - 1]]
}

async function submitSensor() {
  const body = {
    schema_name: sensorForm.value.schema_name,
    description: sensorForm.value.description,
    fields: sensorForm.value.fields,
  }
  let result
  if (editingSensor.value) {
    result = await api.put(`/api/spa/schemas/${editingSensor.value.schema_id}`, body)
  } else {
    result = await api.post(`/api/spa/greenhouses/${id.value}/sensors`, body)
  }
  if (result?.schema_id || result?.ok) {
    const data = await api.get(`/api/spa/greenhouses/${id.value}`)
    sensors.value = data.sensors ?? []
    showAddPanel.value = false
    editingSensor.value = null
    sensorForm.value = { schema_name: '', description: '', fields: [] }
    selectedTemplate.value = ''
  }
}

function openEdit(s: Sensor) {
  editingSensor.value = s
  sensorForm.value = {
    schema_name: s.schema_name,
    description: s.description,
    fields: s.fields.map(f => ({ ...f })),
  }
  selectedTemplate.value = ''
  showAddPanel.value = true
}

function askDeleteSensor(sensorId: number) {
  deleteSensorTarget.value = sensorId
  confirmDeleteSensor.value = true
}

async function doDeleteSensor() {
  if (!deleteSensorTarget.value) return
  await api.del(`/api/spa/schemas/${deleteSensorTarget.value}`)
  sensors.value = sensors.value.filter(s => s.schema_id !== deleteSensorTarget.value)
  confirmDeleteSensor.value = false
  deleteSensorTarget.value = null
}

async function deleteGH() {
  await api.del(`/api/spa/greenhouses/${id.value}`)
  router.push('/greenhouses')
}

function fmt(ts: string) {
  return ts?.slice(0, 16).replace('T', ' ') ?? ''
}

function curlSnippet(sensor: Sensor) {
  const exData: Record<string, any> = {}
  for (const f of sensor.fields) {
    exData[f.name] = f.type === 'boolean' ? true : f.type === 'number' ? 0 : 'value'
  }
  return `curl -X POST /api/data \\
  -H "X-API-Key: ${auth.user?.api_key ?? 'YOUR_API_KEY'}" \\
  -H "Content-Type: application/json" \\
  -d '{
    "greenhouse": "${gh.value?.greenhouse_name ?? 'greenhouse-name'}",
    "schema": "${sensor.schema_name}",
    "device": "sensor-01",
    "data": ${JSON.stringify(exData, null, 4)}
  }'`
}
</script>

<template>
  <AppLayout active-page="greenhouses">
    <div class="max-w-4xl mx-auto">
      <!-- Breadcrumb -->
      <div class="flex items-center gap-2 mb-6 text-sm" style="color: var(--muted-foreground);">
        <RouterLink to="/greenhouses" class="hover:opacity-70">Greenhouses</RouterLink>
        <span>/</span>
        <span class="font-medium" style="color: var(--foreground);">{{ gh?.greenhouse_name ?? '…' }}</span>
      </div>

      <div v-if="loading" class="text-center py-20" style="color: var(--muted-foreground);">Loading…</div>

      <template v-else-if="gh">
        <!-- Header -->
        <div class="rounded-2xl border p-6 mb-6" style="background: var(--card); border-color: var(--border);">
          <div class="flex items-start justify-between gap-4">
            <div>
              <h1 class="text-3xl font-bold" style="font-family: Fraunces, serif;">{{ gh.greenhouse_name }}</h1>
              <div v-if="gh.location" class="text-sm mt-1" style="color: var(--muted-foreground);">📍 {{ gh.location }}</div>
              <div v-if="gh.description" class="text-sm mt-2" style="color: var(--muted-foreground);">{{ gh.description }}</div>
            </div>
            <div class="flex gap-2 shrink-0">
              <RouterLink :to="`/greenhouses/${id}/edit`"
                class="px-3 py-1.5 rounded-xl text-sm border hover:opacity-80"
                style="border-color: var(--border); color: var(--foreground);">
                Edit
              </RouterLink>
              <button @click="confirmDeleteGH = true"
                class="px-3 py-1.5 rounded-xl text-sm border hover:opacity-80"
                style="border-color: rgba(220,38,38,0.3); color: var(--destructive);">
                Delete
              </button>
            </div>
          </div>
        </div>

        <!-- Sensors Section -->
        <div class="mb-6">
          <div class="flex items-center justify-between mb-4">
            <h2 class="text-xl font-bold" style="font-family: Fraunces, serif;">Sensors</h2>
            <button @click="showAddPanel = !showAddPanel; editingSensor = null; sensorForm = { schema_name: '', description: '', fields: [] }; selectedTemplate = ''"
              class="flex items-center gap-2 px-4 py-2 rounded-full text-sm font-medium text-white hover:opacity-90"
              style="background: var(--primary);">
              + Add Sensor
            </button>
          </div>

          <!-- Add/Edit sensor panel -->
          <div v-if="showAddPanel" class="rounded-2xl border p-6 mb-4" style="background: var(--card); border-color: var(--border);">
            <h3 class="font-bold mb-4" style="font-family: Fraunces, serif;">
              {{ editingSensor ? 'Edit Sensor' : 'Add Sensor' }}
            </h3>

            <!-- Template picker -->
            <div v-if="!editingSensor" class="grid grid-cols-4 gap-2 mb-5">
              <button v-for="tpl in TEMPLATES" :key="tpl.id"
                @click="selectTemplate(tpl)"
                :class="['rounded-xl border p-2 text-center text-xs hover:opacity-80 transition-all', selectedTemplate === tpl.id ? 'ring-2' : '']"
                :style="selectedTemplate === tpl.id ? 'border-color: var(--primary); ring-color: var(--primary); background: var(--secondary);' : 'border-color: var(--border); background: var(--muted);'">
                <div class="text-xl mb-1">{{ tpl.icon }}</div>
                <div class="font-medium" style="color: var(--foreground);">{{ tpl.name }}</div>
              </button>
            </div>

            <div class="space-y-4">
              <div class="grid md:grid-cols-2 gap-4">
                <div>
                  <label class="block text-sm font-medium mb-1.5">Schema Name</label>
                  <input v-model="sensorForm.schema_name" type="text" placeholder="Climate Monitor"
                    class="w-full px-3 py-2 rounded-xl border text-sm"
                    style="background: var(--secondary); border-color: var(--border); color: var(--foreground);" />
                </div>
                <div>
                  <label class="block text-sm font-medium mb-1.5">Description</label>
                  <input v-model="sensorForm.description" type="text" placeholder="Optional description"
                    class="w-full px-3 py-2 rounded-xl border text-sm"
                    style="background: var(--secondary); border-color: var(--border); color: var(--foreground);" />
                </div>
              </div>

              <div>
                <div class="flex items-center justify-between mb-2">
                  <label class="text-sm font-medium">Fields</label>
                  <button @click="addField" class="text-xs px-2.5 py-1 rounded-lg border hover:opacity-80"
                    style="border-color: var(--border); color: var(--primary);">
                    + Add Field
                  </button>
                </div>
                <div class="space-y-2">
                  <div v-for="(field, i) in sensorForm.fields" :key="i"
                    class="flex gap-2 items-center">
                    <button @click="moveFieldUp(i)" :disabled="i === 0"
                      class="p-1 rounded hover:opacity-70 disabled:opacity-30">
                      <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="18 15 12 9 6 15"/></svg>
                    </button>
                    <input v-model="field.name" type="text" placeholder="field_name"
                      class="flex-1 px-2.5 py-1.5 rounded-lg border text-sm"
                      style="background: var(--secondary); border-color: var(--border); color: var(--foreground);" />
                    <input v-model="field.unit" type="text" placeholder="unit"
                      class="w-16 px-2.5 py-1.5 rounded-lg border text-sm"
                      style="background: var(--secondary); border-color: var(--border); color: var(--foreground);" />
                    <select v-model="field.type" class="px-2 py-1.5 rounded-lg border text-sm"
                      style="background: var(--secondary); border-color: var(--border); color: var(--foreground);">
                      <option value="number">number</option>
                      <option value="boolean">boolean</option>
                      <option value="text">text</option>
                    </select>
                    <button @click="removeField(i)" class="p-1 rounded hover:opacity-70" style="color: var(--destructive);">
                      <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                    </button>
                  </div>
                </div>
              </div>
            </div>

            <div class="flex gap-3 mt-5">
              <button @click="submitSensor"
                class="px-5 py-2 rounded-full text-sm font-medium text-white hover:opacity-90"
                style="background: var(--primary);">
                {{ editingSensor ? 'Save Changes' : 'Add Sensor' }}
              </button>
              <button @click="showAddPanel = false; editingSensor = null"
                class="px-5 py-2 rounded-full text-sm font-medium border hover:opacity-80"
                style="border-color: var(--border); color: var(--foreground);">
                Cancel
              </button>
            </div>
          </div>

          <!-- Sensor list -->
          <div v-if="sensors.length === 0 && !showAddPanel" class="text-center py-8 rounded-2xl border"
            style="border-color: var(--border); color: var(--muted-foreground);">
            No sensors yet. Add your first sensor above.
          </div>

          <div class="space-y-3">
            <div v-for="s in sensors" :key="s.schema_id"
              class="rounded-2xl border p-5" style="background: var(--card); border-color: var(--border);">
              <div class="flex items-start justify-between gap-4">
                <div class="flex-1 min-w-0">
                  <div class="flex items-center gap-2 flex-wrap">
                    <span class="font-semibold">{{ s.schema_name }}</span>
                    <span class="text-xs px-2 py-0.5 rounded-full"
                      style="background: var(--secondary); color: var(--secondary-foreground);">
                      {{ s.field_count }} field{{ s.field_count !== 1 ? 's' : '' }}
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
                </div>
                <div class="flex gap-2 shrink-0">
                  <button @click="openEdit(s)"
                    class="px-3 py-1.5 rounded-xl text-xs border hover:opacity-80"
                    style="border-color: var(--border); color: var(--foreground);">
                    Edit
                  </button>
                  <button @click="askDeleteSensor(s.schema_id)"
                    class="px-3 py-1.5 rounded-xl text-xs border hover:opacity-80"
                    style="border-color: rgba(220,38,38,0.3); color: var(--destructive);">
                    Remove
                  </button>
                </div>
              </div>

              <!-- API snippet toggle -->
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

        <!-- Recent Readings -->
        <div class="mb-6">
          <h2 class="text-xl font-bold mb-4" style="font-family: Fraunces, serif;">Recent Readings</h2>
          <div v-if="recentReadings.length === 0" class="text-center py-6 rounded-2xl border"
            style="border-color: var(--border); color: var(--muted-foreground);">
            No readings yet
          </div>
          <div v-else class="rounded-2xl border overflow-hidden" style="border-color: var(--border);">
            <table class="w-full text-sm">
              <thead style="background: var(--secondary);">
                <tr>
                  <th class="text-left px-4 py-2.5 font-medium" style="color: var(--muted-foreground);">Time</th>
                  <th class="text-left px-4 py-2.5 font-medium" style="color: var(--muted-foreground);">Schema</th>
                  <th class="text-left px-4 py-2.5 font-medium" style="color: var(--muted-foreground);">Device</th>
                  <th class="text-left px-4 py-2.5 font-medium" style="color: var(--muted-foreground);">Data</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(r, i) in recentReadings" :key="i"
                  class="border-t" style="border-color: var(--border);">
                  <td class="px-4 py-2.5 whitespace-nowrap" style="color: var(--muted-foreground);">{{ fmt(r.recorded_at) }}</td>
                  <td class="px-4 py-2.5">{{ r.schema_name }}</td>
                  <td class="px-4 py-2.5" style="color: var(--muted-foreground);">{{ r.device_id }}</td>
                  <td class="px-4 py-2.5">
                    <span v-for="(v, k) in r.data" :key="k" class="mr-2 text-xs">
                      <span style="color: var(--muted-foreground);">{{ k }}:</span> {{ v }}
                    </span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </template>
    </div>

    <ConfirmModal
      :show="confirmDeleteGH"
      title="Delete greenhouse?"
      message="This will permanently delete this greenhouse and all its data."
      confirm-label="Delete"
      @confirm="deleteGH"
      @cancel="confirmDeleteGH = false"
    />
    <ConfirmModal
      :show="confirmDeleteSensor"
      title="Remove sensor?"
      message="This will remove the sensor schema. Existing readings will be preserved."
      confirm-label="Remove"
      @confirm="doDeleteSensor"
      @cancel="confirmDeleteSensor = false"
    />
  </AppLayout>
</template>
