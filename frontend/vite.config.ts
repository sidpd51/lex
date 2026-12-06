import path from 'node:path'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: { '@': path.resolve(import.meta.dirname, './src') },
  },
  server: {
    port: 5174, // 5173 is used by another local project.
    strictPort: true, // Keycloak redirect URIs are pinned to this exact origin.
    proxy: {
      // Same-origin /api calls in dev; avoids CORS setup until we need it.
      '/api': 'http://127.0.0.1:8000',
    },
  },
})
