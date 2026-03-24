# Virtual Greenhouse — Frontend

Vue 3 + Vite + TypeScript + Tailwind CSS v4 SPA.

## Dev server

```bash
pnpm install
pnpm dev        # http://localhost:5173
```

Requires the Flask backend running on `:5000` (proxied automatically).

## Production build

```bash
pnpm build      # outputs to dist/
pnpm preview    # preview the built app locally
```

## Structure

```
src/
├── api/            API client (fetch wrapper, credentials: include)
├── components/     Sidebar, ConfirmModal
├── layouts/        AppLayout (with sidebar), AuthLayout (centered)
├── pages/          One .vue file per route
├── router/         Vue Router — routes + auth guard + page titles
├── stores/         Pinia — auth store (session-based)
└── style.css       Tailwind + CSS design tokens (fonts, colors)
```

## Pages

| Route | Page |
|-------|------|
| `/` | Landing |
| `/login` `/register` | Auth |
| `/dashboard` | Stats + greenhouse status |
| `/overview` | Charts (Chart.js line / bar / gauge) |
| `/greenhouses` | Greenhouse list |
| `/greenhouses/:id` | Greenhouse detail + sensors |
| `/data` | Sensor data table (search, filter, sort, paginate) |
| `/notifications` | Alert rules + recent alerts |
| `/schemas` | Global sensor templates |
| `/settings` | Profile + API key |
