import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5174, // 5173 is used by another local project.
    strictPort: true, // Keycloak redirect URIs will be pinned to this exact origin in Step 1.
    proxy: {
      // Same-origin /api calls in dev; avoids CORS setup until we need it.
      '/api': 'http://127.0.0.1:8000',
    },
  },
})
