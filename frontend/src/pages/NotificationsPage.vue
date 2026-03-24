<script setup lang="ts">
import { ref, onMounted } from 'vue'
import AppLayout from '@/layouts/AppLayout.vue'
import ConfirmModal from '@/components/ConfirmModal.vue'
import { api } from '@/api'

interface Rule {
  rule_id: number
  schema_name: string
  field: string
  condition: string
  threshold: number
  message: string
  enabled: boolean
  greenhouse_name: string | null
  greenhouse_id: number | null
  schema_id: number
}

interface AlertItem {
  alert_id: number
  field: string
  value: number
  condition: string
  threshold: number
  message: string
  greenhouse_name: string
  triggered_at: string
  acknowledged: boolean
}

interface Schema {
  schema_id: number
  schema_name: string
  fields: { name: string }[]
}

interface Greenhouse {
  greenhouse_id: number
  greenhouse_name: string
}

const rules = ref<Rule[]>([])
const alerts = ref<AlertItem[]>([])
const schemas = ref<Schema[]>([])
const greenhouses = ref<Greenhouse[]>([])
const loading = ref(true)

const showCreatePanel = ref(false)
const showEditPanel = ref(false)
const editingRule = ref<Rule | null>(null)

const form = ref({
  schema_id: '',
  field: '',
  greenhouse_id: '',
  condition: '>',
  threshold: '',
  message: '',
})

const editForm = ref({
  schema_id: '',
  field: '',
  greenhouse_id: '',
  condition: '>',
  threshold: '',
  message: '',
})

const schemaFieldsForCreate = ref<string[]>([])
const schemaFieldsForEdit = ref<string[]>([])

const confirmDelete = ref(false)
const deleteTarget = ref<number | null>(null)

onMounted(async () => {
  try {
    const data = await api.get('/api/spa/notifications')
    rules.value = data.rules ?? []
    alerts.value = data.recent_alerts ?? []
    schemas.value = data.schemas ?? []
    greenhouses.value = data.greenhouses ?? []
  } finally {
    loading.value = false
  }
})

function onSchemaChange(schemaId: string, target: 'create' | 'edit') {
  const s = schemas.value.find(s => s.schema_id === Number(schemaId))
  const fields = s?.fields.map(f => f.name) ?? []
  if (target === 'create') {
    schemaFieldsForCreate.value = fields
    form.value.field = ''
  } else {
    schemaFieldsForEdit.value = fields
    editForm.value.field = ''
  }
}

async function submitCreate() {
  const body = {
    schema_id: Number(form.value.schema_id),
    field: form.value.field,
    greenhouse_id: form.value.greenhouse_id ? Number(form.value.greenhouse_id) : null,
    condition: form.value.condition,
    threshold: Number(form.value.threshold),
    message: form.value.message,
  }
  const result = await api.post('/api/spa/rules', body)
  if (result?.rule_id) {
    rules.value.push(result)
    showCreatePanel.value = false
    form.value = { schema_id: '', field: '', greenhouse_id: '', condition: '>', threshold: '', message: '' }
    schemaFieldsForCreate.value = []
  }
}

function openEdit(r: Rule) {
  editingRule.value = r
  editForm.value = {
    schema_id: String(r.schema_id),
    field: r.field,
    greenhouse_id: r.greenhouse_id ? String(r.greenhouse_id) : '',
    condition: r.condition,
    threshold: String(r.threshold),
    message: r.message,
  }
  const s = schemas.value.find(s => s.schema_id === r.schema_id)
  schemaFieldsForEdit.value = s?.fields.map(f => f.name) ?? []
  showEditPanel.value = true
  showCreatePanel.value = false
}

async function submitEdit() {
  if (!editingRule.value) return
  const body = {
    schema_id: Number(editForm.value.schema_id),
    field: editForm.value.field,
    greenhouse_id: editForm.value.greenhouse_id ? Number(editForm.value.greenhouse_id) : null,
    condition: editForm.value.condition,
    threshold: Number(editForm.value.threshold),
    message: editForm.value.message,
  }
  const result = await api.put(`/api/spa/rules/${editingRule.value.rule_id}`, body)
  if (result?.rule_id) {
    const idx = rules.value.findIndex(r => r.rule_id === result.rule_id)
    if (idx !== -1) rules.value[idx] = result
    showEditPanel.value = false
    editingRule.value = null
  }
}

async function toggleEnabled(rule: Rule) {
  const result = await api.post(`/api/spa/notifications/rules/${rule.rule_id}/toggle`)
  if (result?.ok) {
    rule.enabled = result.enabled
  }
}

function askDelete(id: number) {
  deleteTarget.value = id
  confirmDelete.value = true
}

async function doDelete() {
  if (!deleteTarget.value) return
  await api.del(`/api/spa/rules/${deleteTarget.value}`)
  rules.value = rules.value.filter(r => r.rule_id !== deleteTarget.value)
  confirmDelete.value = false
  deleteTarget.value = null
}

async function ackAlert(alertId: number) {
  await api.post(`/api/spa/notifications/alerts/${alertId}/ack`)
  const a = alerts.value.find(a => a.alert_id === alertId)
  if (a) a.acknowledged = true
}

function fmt(ts: string) {
  return ts?.slice(0, 16).replace('T', ' ') ?? ''
}
</script>

<template>
  <AppLayout active-page="notifications">
    <div class="max-w-5xl mx-auto">
      <div class="flex items-center justify-between mb-8">
        <h1 class="text-3xl font-bold" style="font-family: Fraunces, serif;">Alerts</h1>
        <button @click="showCreatePanel = !showCreatePanel; showEditPanel = false"
          class="flex items-center gap-2 px-4 py-2 rounded-full text-sm font-medium text-white hover:opacity-90"
          style="background: var(--primary);">
          + New Rule
        </button>
      </div>

      <!-- Create panel -->
      <div v-if="showCreatePanel" class="rounded-2xl border p-6 mb-6" style="background: var(--card); border-color: var(--border);">
        <h2 class="font-bold text-lg mb-4" style="font-family: Fraunces, serif;">Create Alert Rule</h2>
        <div class="grid md:grid-cols-2 gap-4">
          <div>
            <label class="block text-sm font-medium mb-1.5">Schema</label>
            <select v-model="form.schema_id" @change="onSchemaChange(form.schema_id, 'create')"
              class="w-full px-3 py-2 rounded-xl border text-sm"
              style="background: var(--secondary); border-color: var(--border); color: var(--foreground);">
              <option value="">Select schema…</option>
              <option v-for="s in schemas" :key="s.schema_id" :value="s.schema_id">{{ s.schema_name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium mb-1.5">Field</label>
            <div class="flex gap-2">
              <select v-if="schemaFieldsForCreate.length > 0" v-model="form.field"
                class="flex-1 px-3 py-2 rounded-xl border text-sm"
                style="background: var(--secondary); border-color: var(--border); color: var(--foreground);">
                <option value="">Select field…</option>
                <option v-for="f in schemaFieldsForCreate" :key="f" :value="f">{{ f }}</option>
              </select>
              <input v-else v-model="form.field" type="text" placeholder="field_name"
                class="flex-1 px-3 py-2 rounded-xl border text-sm"
                style="background: var(--secondary); border-color: var(--border); color: var(--foreground);" />
            </div>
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
            <label class="block text-sm font-medium mb-1.5">Condition</label>
            <select v-model="form.condition" class="w-full px-3 py-2 rounded-xl border text-sm"
              style="background: var(--secondary); border-color: var(--border); color: var(--foreground);">
              <option value=">">&gt; greater than</option>
              <option value="<">&lt; less than</option>
              <option value=">=">&gt;= greater or equal</option>
              <option value="<=">&lt;= less or equal</option>
              <option value="=">=  equal to</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium mb-1.5">Threshold</label>
            <input v-model="form.threshold" type="number" step="any" placeholder="0"
              class="w-full px-3 py-2 rounded-xl border text-sm"
              style="background: var(--secondary); border-color: var(--border); color: var(--foreground);" />
          </div>
          <div>
            <label class="block text-sm font-medium mb-1.5">Message</label>
            <input v-model="form.message" type="text" placeholder="Alert message…"
              class="w-full px-3 py-2 rounded-xl border text-sm"
              style="background: var(--secondary); border-color: var(--border); color: var(--foreground);" />
          </div>
        </div>
        <div class="flex gap-3 mt-5">
          <button @click="submitCreate"
            class="px-5 py-2 rounded-full text-sm font-medium text-white hover:opacity-90"
            style="background: var(--primary);">
            Create Rule
          </button>
          <button @click="showCreatePanel = false"
            class="px-5 py-2 rounded-full text-sm font-medium border hover:opacity-80"
            style="border-color: var(--border); color: var(--foreground);">
            Cancel
          </button>
        </div>
      </div>

      <!-- Edit panel -->
      <div v-if="showEditPanel" class="rounded-2xl border p-6 mb-6" style="background: var(--card); border-color: var(--border);">
        <h2 class="font-bold text-lg mb-4" style="font-family: Fraunces, serif;">Edit Rule</h2>
        <div class="grid md:grid-cols-2 gap-4">
          <div>
            <label class="block text-sm font-medium mb-1.5">Schema</label>
            <select v-model="editForm.schema_id" @change="onSchemaChange(editForm.schema_id, 'edit')"
              class="w-full px-3 py-2 rounded-xl border text-sm"
              style="background: var(--secondary); border-color: var(--border); color: var(--foreground);">
              <option v-for="s in schemas" :key="s.schema_id" :value="s.schema_id">{{ s.schema_name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium mb-1.5">Field</label>
            <div class="flex gap-2">
              <select v-if="schemaFieldsForEdit.length > 0" v-model="editForm.field"
                class="flex-1 px-3 py-2 rounded-xl border text-sm"
                style="background: var(--secondary); border-color: var(--border); color: var(--foreground);">
                <option v-for="f in schemaFieldsForEdit" :key="f" :value="f">{{ f }}</option>
              </select>
              <input v-else v-model="editForm.field" type="text"
                class="flex-1 px-3 py-2 rounded-xl border text-sm"
                style="background: var(--secondary); border-color: var(--border); color: var(--foreground);" />
            </div>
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
            <label class="block text-sm font-medium mb-1.5">Condition</label>
            <select v-model="editForm.condition" class="w-full px-3 py-2 rounded-xl border text-sm"
              style="background: var(--secondary); border-color: var(--border); color: var(--foreground);">
              <option value=">">&gt;</option>
              <option value="<">&lt;</option>
              <option value=">=">&gt;=</option>
              <option value="<=">&lt;=</option>
              <option value="=">=</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium mb-1.5">Threshold</label>
            <input v-model="editForm.threshold" type="number" step="any"
              class="w-full px-3 py-2 rounded-xl border text-sm"
              style="background: var(--secondary); border-color: var(--border); color: var(--foreground);" />
          </div>
          <div>
            <label class="block text-sm font-medium mb-1.5">Message</label>
            <input v-model="editForm.message" type="text"
              class="w-full px-3 py-2 rounded-xl border text-sm"
              style="background: var(--secondary); border-color: var(--border); color: var(--foreground);" />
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

      <div v-if="loading" class="text-center py-20" style="color: var(--muted-foreground);">Loading…</div>

      <div v-else class="flex gap-6 flex-col md:flex-row">
        <!-- Rules (2/3) -->
        <div class="flex-1 md:flex-[2]">
          <h2 class="text-lg font-bold mb-4" style="font-family: Fraunces, serif;">Active Rules</h2>
          <div v-if="rules.length === 0" class="text-center py-8 rounded-2xl border"
            style="border-color: var(--border); color: var(--muted-foreground);">
            No alert rules yet
          </div>
          <div class="space-y-3">
            <div v-for="r in rules" :key="r.rule_id"
              class="rounded-2xl border p-4" style="background: var(--card); border-color: var(--border);">
              <div class="flex items-start justify-between gap-4">
                <div>
                  <div class="font-semibold text-sm">
                    {{ r.field }} {{ r.condition }} {{ r.threshold }}
                    <span v-if="r.greenhouse_name" class="ml-2 text-xs px-2 py-0.5 rounded-full"
                      style="background: var(--secondary); color: var(--secondary-foreground);">
                      {{ r.greenhouse_name }}
                    </span>
                  </div>
                  <div v-if="r.message" class="text-sm mt-0.5" style="color: var(--muted-foreground);">{{ r.message }}</div>
                  <div class="text-xs mt-1" style="color: var(--muted-foreground);">{{ r.schema_name }}</div>
                </div>
                <div class="flex items-center gap-2 shrink-0">
                  <button @click="openEdit(r)"
                    class="px-2.5 py-1 rounded-lg text-xs border hover:opacity-80"
                    style="border-color: var(--border); color: var(--foreground);">
                    Edit
                  </button>
                  <button @click="toggleEnabled(r)"
                    :class="['px-2.5 py-1 rounded-lg text-xs border hover:opacity-80']"
                    :style="r.enabled ? 'border-color: var(--primary); color: var(--primary);' : 'border-color: var(--border); color: var(--muted-foreground);'">
                    {{ r.enabled ? 'Enabled' : 'Disabled' }}
                  </button>
                  <button @click="askDelete(r.rule_id)"
                    class="px-2.5 py-1 rounded-lg text-xs border hover:opacity-80"
                    style="border-color: rgba(220,38,38,0.3); color: var(--destructive);">
                    Delete
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Recent Alerts (1/3) -->
        <div class="flex-1">
          <h2 class="text-lg font-bold mb-4" style="font-family: Fraunces, serif;">
            Recent Alerts
            <span v-if="alerts.filter(a => !a.acknowledged).length > 0"
              class="ml-2 text-sm px-2 py-0.5 rounded-full"
              style="background: rgba(220,38,38,0.15); color: var(--destructive);">
              {{ alerts.filter(a => !a.acknowledged).length }}
            </span>
          </h2>
          <div v-if="alerts.length === 0" class="text-center py-8 rounded-2xl border"
            style="border-color: var(--border); color: var(--muted-foreground);">
            No alerts yet
          </div>
          <div class="space-y-2">
            <div v-for="a in alerts" :key="a.alert_id"
              class="rounded-xl border p-3"
              :style="!a.acknowledged ? 'background: rgba(254,226,226,0.4); border-color: rgba(220,38,38,0.2);' : `background: var(--card); border-color: var(--border);`">
              <div class="flex items-start justify-between gap-2">
                <div class="flex-1 min-w-0">
                  <div class="font-medium text-sm">
                    {{ a.greenhouse_name }} — {{ a.field }}
                    <span class="font-normal" style="color: var(--muted-foreground);">= {{ a.value }}</span>
                  </div>
                  <div class="text-xs mt-0.5" style="color: var(--muted-foreground);">
                    {{ a.condition }} {{ a.threshold }} · {{ fmt(a.triggered_at) }}
                  </div>
                  <div v-if="a.message" class="text-xs mt-1">{{ a.message }}</div>
                </div>
                <button v-if="!a.acknowledged" @click="ackAlert(a.alert_id)"
                  class="shrink-0 px-2 py-1 rounded-lg text-xs hover:opacity-80"
                  style="background: rgba(220,38,38,0.1); color: var(--destructive);">
                  Ack
                </button>
                <span v-else class="shrink-0 text-xs px-2 py-1 rounded-lg"
                  style="background: var(--secondary); color: var(--muted-foreground);">
                  Acked
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <ConfirmModal
      :show="confirmDelete"
      title="Delete rule?"
      message="This will permanently delete the alert rule."
      confirm-label="Delete"
      @confirm="doDelete"
      @cancel="confirmDelete = false"
    />
  </AppLayout>
</template>
