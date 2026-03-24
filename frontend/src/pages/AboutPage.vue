<script setup lang="ts">
import { RouterLink } from 'vue-router'

const curlExample = `curl -X POST https://yourdomain/api/data \\
  -H "X-API-Key: your_api_key" \\
  -H "Content-Type: application/json" \\
  -d '{
    "greenhouse": "north-wing",
    "schema": "climate",
    "device": "sensor-01",
    "data": {
      "temperature_c": 24.5,
      "humidity_pct": 68,
      "co2_ppm": 412
    }
  }'`
</script>

<template>
  <div class="min-h-screen" style="background: var(--background); color: var(--foreground);">
    <!-- Header -->
    <header class="border-b sticky top-0 z-20 backdrop-blur-sm" style="background: rgba(255,255,255,0.8); border-color: var(--border);">
      <div class="max-w-6xl mx-auto px-4 h-16 flex items-center justify-between">
        <div class="flex items-center gap-2">
          <span class="text-2xl">🌿</span>
          <span class="font-bold text-lg" style="font-family: Fraunces, serif; color: var(--primary);">Virtual Greenhouse</span>
        </div>
        <div class="flex items-center gap-3">
          <RouterLink to="/login"
            class="px-4 py-2 rounded-full text-sm font-medium border hover:opacity-80 transition-opacity"
            style="border-color: var(--border); color: var(--foreground);">
            Sign in
          </RouterLink>
          <RouterLink to="/register"
            class="px-4 py-2 rounded-full text-sm font-medium text-white hover:opacity-90 transition-opacity"
            style="background: var(--primary);">
            Get Started
          </RouterLink>
        </div>
      </div>
    </header>

    <!-- Hero -->
    <section class="max-w-6xl mx-auto px-4 py-20 text-center">
      <div class="inline-flex items-center gap-2 px-3 py-1 rounded-full text-sm mb-6 border"
        style="background: var(--secondary); border-color: var(--border); color: var(--secondary-foreground);">
        <span class="w-2 h-2 rounded-full inline-block" style="background: var(--primary);"></span>
        Open-source sensor monitoring
      </div>
      <h1 class="text-5xl md:text-6xl font-bold mb-6 leading-tight" style="font-family: Fraunces, serif; color: var(--foreground);">
        Monitor your greenhouse<br />with ease
      </h1>
      <p class="text-xl mb-10 max-w-2xl mx-auto" style="color: var(--muted-foreground);">
        A flexible platform to collect, visualize and alert on sensor data from your greenhouses.
        Define your own schemas, connect any device.
      </p>
      <div class="flex gap-4 justify-center flex-wrap">
        <RouterLink to="/register"
          class="px-6 py-3 rounded-full font-semibold text-white hover:opacity-90 transition-opacity"
          style="background: var(--primary);">
          Get started free
        </RouterLink>
        <RouterLink to="/login"
          class="px-6 py-3 rounded-full font-semibold border hover:opacity-80 transition-opacity"
          style="border-color: var(--border); color: var(--foreground);">
          Sign in
        </RouterLink>
      </div>

      <!-- Demo card -->
      <div class="mt-16 max-w-sm mx-auto rounded-2xl border p-6 text-left shadow-lg"
        style="background: var(--card); border-color: var(--border);">
        <div class="flex items-center justify-between mb-4">
          <span class="font-semibold" style="font-family: Fraunces, serif;">North Wing</span>
          <span class="text-xs px-2 py-0.5 rounded-full" style="background: var(--secondary); color: var(--secondary-foreground);">Live</span>
        </div>
        <div class="grid grid-cols-2 gap-4">
          <div class="rounded-xl p-3" style="background: var(--secondary);">
            <div class="text-xs mb-1" style="color: var(--muted-foreground);">Humidity</div>
            <div class="text-2xl font-bold" style="color: var(--primary);">72%</div>
          </div>
          <div class="rounded-xl p-3" style="background: var(--secondary);">
            <div class="text-xs mb-1" style="color: var(--muted-foreground);">Temperature</div>
            <div class="text-2xl font-bold" style="color: var(--primary);">29°C</div>
          </div>
        </div>
        <div class="mt-3 text-xs" style="color: var(--muted-foreground);">Last updated: just now</div>
      </div>
    </section>

    <!-- Features -->
    <section class="max-w-6xl mx-auto px-4 py-16">
      <h2 class="text-3xl font-bold text-center mb-12" style="font-family: Fraunces, serif;">Everything you need</h2>
      <div class="grid md:grid-cols-3 gap-6">
        <div class="rounded-2xl border p-6" style="background: var(--card); border-color: var(--border);">
          <div class="text-3xl mb-4">📡</div>
          <h3 class="font-bold text-lg mb-2" style="font-family: Fraunces, serif;">Live Sensor Readings</h3>
          <p class="text-sm" style="color: var(--muted-foreground);">
            Receive real-time sensor data from any device via a simple REST API. Track temperature, humidity, CO₂, and more.
          </p>
        </div>
        <div class="rounded-2xl border p-6" style="background: var(--card); border-color: var(--border);">
          <div class="text-3xl mb-4">🏡</div>
          <h3 class="font-bold text-lg mb-2" style="font-family: Fraunces, serif;">Greenhouse Profiles</h3>
          <p class="text-sm" style="color: var(--muted-foreground);">
            Organize sensors by greenhouse. Create multiple environments, each with their own sensors and alert rules.
          </p>
        </div>
        <div class="rounded-2xl border p-6" style="background: var(--card); border-color: var(--border);">
          <div class="text-3xl mb-4">🔧</div>
          <h3 class="font-bold text-lg mb-2" style="font-family: Fraunces, serif;">Schema Freedom</h3>
          <p class="text-sm" style="color: var(--muted-foreground);">
            Define custom schemas for any sensor type. Use our templates or create your own fields from scratch.
          </p>
        </div>
      </div>
    </section>

    <!-- Integration -->
    <section class="max-w-6xl mx-auto px-4 py-16">
      <div class="rounded-2xl border p-8 md:p-12" style="background: var(--card); border-color: var(--border);">
        <h2 class="text-3xl font-bold mb-4" style="font-family: Fraunces, serif;">Simple integration</h2>
        <p class="mb-8" style="color: var(--muted-foreground);">Send sensor data with a single HTTP request. Works with any programming language or IoT device.</p>
        <pre class="rounded-xl p-4 text-sm overflow-x-auto code-block"
          style="background: var(--muted); color: var(--foreground); font-family: ui-monospace, monospace;">{{ curlExample }}</pre>
      </div>
    </section>

    <!-- Footer -->
    <footer class="border-t py-8 text-center text-sm" style="border-color: var(--border); color: var(--muted-foreground);">
      <div class="max-w-6xl mx-auto px-4">
        <div class="flex items-center justify-center gap-2 mb-2">
          <span>🌿</span>
          <span style="font-family: Fraunces, serif; font-weight: 600;">Virtual Greenhouse</span>
        </div>
        <p>Open-source sensor monitoring for your greenhouse</p>
      </div>
    </footer>
  </div>
</template>
