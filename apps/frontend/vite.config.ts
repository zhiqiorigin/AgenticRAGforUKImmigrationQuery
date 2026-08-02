import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { fileURLToPath, URL } from 'node:url'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      '@ukimmigrationcompass/application-domain': fileURLToPath(
        new URL('../../packages/application-domain/src/index.ts', import.meta.url),
      ),
    },
  },
})
