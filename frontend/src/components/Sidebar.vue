<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const props = defineProps<{ activePage: string }>()

const auth = useAuthStore()
const router = useRouter()

const collapsed = ref(false)
const mobileOpen = ref(false)
const popoverOpen = ref(false)

onMounted(() => {
  const saved = localStorage.getItem('sidebar-collapsed')
  if (saved !== null) collapsed.value = saved === 'true'
})

function toggleCollapse() {
  collapsed.value = !collapsed.value
  localStorage.setItem('sidebar-collapsed', String(collapsed.value))
}

function toggleMobile() {
  mobileOpen.value = !mobileOpen.value
}

function closeMobile() {
  mobileOpen.value = false
}

function togglePopover() {
  popoverOpen.value = !popoverOpen.value
}

async function handleLogout() {
  popoverOpen.value = false
  mobileOpen.value = false
  await auth.logout()
  router.push('/login')
}

function closePopoverOnOutside(e: MouseEvent) {
  const target = e.target as HTMLElement
  if (!target.closest('.user-popover-area')) {
    popoverOpen.value = false
  }
}

onMounted(() => document.addEventListener('click', closePopoverOnOutside))
onBeforeUnmount(() => document.removeEventListener('click', closePopoverOnOutside))

const userInitial = computed(() => (auth.user?.username?.[0] ?? '?').toUpperCase())
const username = computed(() => auth.user?.username ?? '')

const navItems = [
  { id: 'dashboard', label: 'Dashboard', href: '/dashboard', svgPaths: [
    { tag: 'rect', attrs: 'width="7" height="9" x="3" y="3" rx="1"' },
    { tag: 'rect', attrs: 'width="7" height="5" x="14" y="3" rx="1"' },
    { tag: 'rect', attrs: 'width="7" height="9" x="14" y="12" rx="1"' },
    { tag: 'rect', attrs: 'width="7" height="5" x="3" y="16" rx="1"' },
  ]},
  { id: 'overview', label: 'Overview', href: '/overview', svgPaths: [
    { tag: 'line', attrs: 'x1="18" x2="18" y1="20" y2="10"' },
    { tag: 'line', attrs: 'x1="12" x2="12" y1="20" y2="4"' },
    { tag: 'line', attrs: 'x1="6" x2="6" y1="20" y2="14"' },
    { tag: 'line', attrs: 'x1="2" x2="22" y1="20" y2="20"' },
  ]},
]

const navItems2 = [
  { id: 'greenhouses', label: 'Greenhouses', href: '/greenhouses', svgPaths: [
    { tag: 'path', attrs: 'd="M12 22V12"' },
    { tag: 'path', attrs: 'd="M5 12H2a10 10 0 0 0 20 0h-3"' },
    { tag: 'path', attrs: 'd="M8 6h.01"' },
    { tag: 'path', attrs: 'd="M16 6h.01"' },
    { tag: 'path', attrs: 'd="M12 6h.01"' },
    { tag: 'path', attrs: 'd="M12 3a4 4 0 0 0-4 4h8a4 4 0 0 0-4-4z"' },
  ]},
  { id: 'sensors', label: 'Data', href: '/data', svgPaths: [
    { tag: 'path', attrs: 'd="M3 3v18h18"' },
    { tag: 'path', attrs: 'd="m19 9-5 5-4-4-3 3"' },
  ]},
  { id: 'notifications', label: 'Alerts', href: '/notifications', svgPaths: [
    { tag: 'path', attrs: 'd="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"' },
    { tag: 'path', attrs: 'd="M10.3 21a1.94 1.94 0 0 0 3.4 0"' },
  ]},
]
</script>

<template>
  <!-- Mobile topbar -->
  <div class="md:hidden fixed top-0 left-0 right-0 z-30 flex items-center gap-3 px-4 h-14 border-b"
    style="background: var(--sidebar); border-color: var(--sidebar-border);">
    <button @click="toggleMobile" class="p-1.5 rounded-lg hover:opacity-70 transition-opacity">
      <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none"
        stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <line x1="3" x2="21" y1="6" y2="6"/>
        <line x1="3" x2="21" y1="12" y2="12"/>
        <line x1="3" x2="21" y1="18" y2="18"/>
      </svg>
    </button>
    <span class="font-semibold text-sm" style="font-family: Fraunces, serif; color: var(--sidebar-foreground);">Virtual Greenhouse</span>
  </div>

  <!-- Mobile backdrop -->
  <div v-if="mobileOpen" @click="closeMobile"
    class="md:hidden fixed inset-0 z-40 bg-black/40 backdrop-blur-sm transition-opacity" />

  <!-- Sidebar aside -->
  <aside
    id="sidebar"
    :class="[
      'flex flex-col h-screen sticky top-0 transition-all duration-300 border-r shrink-0 z-50',
      'max-md:fixed max-md:inset-y-0 max-md:left-0',
      collapsed ? 'w-12' : 'w-56',
      mobileOpen ? 'max-md:translate-x-0' : 'max-md:-translate-x-full',
    ]"
    style="background: var(--sidebar); border-color: var(--sidebar-border);"
  >
    <!-- Header -->
    <div class="flex items-center h-14 px-2 border-b shrink-0" style="border-color: var(--sidebar-border);">
      <button @click="toggleCollapse"
        class="hidden md:flex p-1.5 rounded-lg hover:opacity-70 transition-opacity shrink-0">
        <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none"
          stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <line x1="3" x2="21" y1="6" y2="6"/>
          <line x1="3" x2="21" y1="12" y2="12"/>
          <line x1="3" x2="21" y1="18" y2="18"/>
        </svg>
      </button>
      <span v-if="!collapsed"
        class="ml-2 font-semibold text-sm truncate"
        style="font-family: Fraunces, serif; color: var(--sidebar-foreground);">
        Virtual Greenhouse
      </span>
    </div>

    <!-- Nav -->
    <nav class="flex-1 overflow-y-auto py-3 px-2">
      <ul class="space-y-0.5">
        <li v-for="item in navItems" :key="item.id">
          <RouterLink :to="item.href" @click="closeMobile"
            :class="[
              'flex items-center gap-2.5 px-2 py-2 rounded-xl text-sm font-medium transition-colors',
              props.activePage === item.id
                ? 'text-white'
                : 'hover:opacity-80',
            ]"
            :style="props.activePage === item.id
              ? 'background: var(--sidebar-primary); color: var(--sidebar-primary-foreground);'
              : 'color: var(--sidebar-foreground);'"
          >
            <svg xmlns="http://www.w3.org/2000/svg" :width="collapsed ? 20 : 18" :height="collapsed ? 20 : 18"
              viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"
              stroke-linecap="round" stroke-linejoin="round" class="shrink-0"
              v-html="item.svgPaths.map(p => `<${p.tag} ${p.attrs}/>`).join('')"
            />
            <span v-if="!collapsed" class="truncate">{{ item.label }}</span>
          </RouterLink>
        </li>

        <li class="my-1">
          <hr style="border-color: var(--sidebar-border);" />
        </li>

        <li v-for="item in navItems2" :key="item.id">
          <RouterLink :to="item.href" @click="closeMobile"
            :class="[
              'flex items-center gap-2.5 px-2 py-2 rounded-xl text-sm font-medium transition-colors',
              props.activePage === item.id
                ? 'text-white'
                : 'hover:opacity-80',
            ]"
            :style="props.activePage === item.id
              ? 'background: var(--sidebar-primary); color: var(--sidebar-primary-foreground);'
              : 'color: var(--sidebar-foreground);'"
          >
            <svg xmlns="http://www.w3.org/2000/svg" :width="collapsed ? 20 : 18" :height="collapsed ? 20 : 18"
              viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"
              stroke-linecap="round" stroke-linejoin="round" class="shrink-0"
              v-html="item.svgPaths.map(p => `<${p.tag} ${p.attrs}/>`).join('')"
            />
            <span v-if="!collapsed" class="truncate">{{ item.label }}</span>
          </RouterLink>
        </li>
      </ul>
    </nav>

    <!-- Footer / user area -->
    <div class="shrink-0 border-t px-2 py-2 relative user-popover-area" style="border-color: var(--sidebar-border);">
      <!-- Popover -->
      <div v-if="popoverOpen"
        class="absolute bottom-full left-2 right-2 mb-1 rounded-xl shadow-lg border p-1 z-50"
        style="background: var(--popover); border-color: var(--border);">
        <RouterLink to="/settings" @click="popoverOpen = false; closeMobile()"
          class="flex items-center gap-2 px-3 py-2 rounded-lg text-sm hover:opacity-80 transition-opacity"
          style="color: var(--foreground);">
          <svg xmlns="http://www.w3.org/2000/svg" width="15" height="15" viewBox="0 0 24 24" fill="none"
            stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/>
            <circle cx="12" cy="12" r="3"/>
          </svg>
          Settings
        </RouterLink>
        <button @click="handleLogout"
          class="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm hover:opacity-80 transition-opacity text-left"
          style="color: var(--destructive);">
          <svg xmlns="http://www.w3.org/2000/svg" width="15" height="15" viewBox="0 0 24 24" fill="none"
            stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/>
            <polyline points="16 17 21 12 16 7"/>
            <line x1="21" x2="9" y1="12" y2="12"/>
          </svg>
          Logout
        </button>
      </div>

      <!-- User button -->
      <button @click.stop="togglePopover"
        :class="[
          'flex items-center gap-2 w-full px-2 py-1.5 rounded-xl hover:opacity-80 transition-opacity',
          collapsed ? 'justify-center' : '',
        ]">
        <div class="w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold shrink-0 text-white"
          style="background: var(--sidebar-primary);">
          {{ userInitial }}
        </div>
        <span v-if="!collapsed" class="text-sm truncate font-medium" style="color: var(--sidebar-foreground);">
          {{ username }}
        </span>
      </button>
    </div>
  </aside>

  <!-- Mobile offset spacer -->
  <div class="md:hidden h-14 shrink-0" />
</template>
