<script setup lang="ts">
defineProps<{
  show: boolean
  title: string
  message: string
  confirmLabel?: string
  confirmStyle?: string
}>()

const emit = defineEmits<{
  confirm: []
  cancel: []
}>()
</script>

<template>
  <Teleport to="body">
    <div v-if="show" class="fixed inset-0 z-[100] flex items-center justify-center p-4">
      <div class="absolute inset-0 bg-black/50 backdrop-blur-sm" @click="emit('cancel')" />
      <div class="relative rounded-2xl shadow-xl border p-6 w-full max-w-md"
        style="background: var(--card); border-color: var(--border);">
        <h3 class="text-lg font-semibold mb-2" style="color: var(--card-foreground);">{{ title }}</h3>
        <p class="text-sm mb-6" style="color: var(--muted-foreground);">{{ message }}</p>
        <div class="flex gap-3 justify-end">
          <button @click="emit('cancel')"
            class="px-4 py-2 rounded-xl text-sm font-medium border hover:opacity-80 transition-opacity"
            style="background: var(--secondary); color: var(--secondary-foreground); border-color: var(--border);">
            Cancel
          </button>
          <button @click="emit('confirm')"
            :class="['px-4 py-2 rounded-xl text-sm font-medium hover:opacity-80 transition-opacity', confirmStyle || '']"
            :style="!confirmStyle ? 'background: var(--destructive); color: white;' : ''">
            {{ confirmLabel || 'Confirm' }}
          </button>
        </div>
      </div>
    </div>
  </Teleport>
</template>
