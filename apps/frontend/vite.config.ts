import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { visualizer } from 'rollup-plugin-visualizer'
import { fileURLToPath, URL } from 'node:url'

// https://vite.dev/config/
export default defineConfig(({ mode, isSsrBuild }) => ({
  plugins: [
    react(),
    tailwindcss(),
    ...(!isSsrBuild && mode === 'analyze'
      ? [visualizer({ filename: 'dist/stats.html', template: 'treemap', gzipSize: true, brotliSize: true })]
      : []),
  ],
  resolve: {
    alias: {
      '@ukimmigrationcompass/application-domain': fileURLToPath(
        new URL('../../packages/application-domain/src/index.ts', import.meta.url),
      ),
    },
  },
  // SSR build outputs a Node.js-compatible bundle consumed by the NestJS BFF.
  // Workspace packages must be bundled (not externalized) since they live
  // outside the frontend's node_modules tree.
  ssr: {
    noExternal: [
      '@ukimmigrationcompass/application-domain',
      '@ukimmigrationcompass/utils',
    ],
  },
  build: isSsrBuild
    ? {
        outDir: 'dist/server',
        ssr: 'src/entry-server.tsx',
        rollupOptions: {
          output: {
            entryFileNames: 'entry-server.js',
          },
        },
      }
    : {
        // Client build stays at dist/ (default).
        // CSS is extracted automatically by the Tailwind plugin.
      },
}))
