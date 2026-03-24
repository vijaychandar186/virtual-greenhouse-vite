<script setup lang="ts">
import Sidebar from '@/components/Sidebar.vue'

defineProps<{ activePage: string }>()
</script>

<template>
  <div class="flex min-h-screen">
    <Sidebar :active-page="activePage" />
    <main class="flex-1 overflow-auto p-6">
      <slot />
    </main>
  </div>
</template>
