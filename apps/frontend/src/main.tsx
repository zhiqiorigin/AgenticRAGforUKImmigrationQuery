import { StrictMode } from 'react'
import { createRoot, hydrateRoot } from 'react-dom/client'
import { QueryClientProvider } from '@tanstack/react-query'
import './index.css'
import App from './App.tsx'
import { startNavigationTelemetry, startWebVitalsTelemetry } from './features/telemetry'
import { applicationQueryClient } from './api/applicationQueries'
import { router } from './routes/router'

startWebVitalsTelemetry()
startNavigationTelemetry(router)

const rootElement = document.getElementById('root')!

const app = (
  <StrictMode>
    <QueryClientProvider client={applicationQueryClient}>
      <App />
    </QueryClientProvider>
  </StrictMode>
)

// Hydrate if the server pre-rendered content; otherwise create a fresh root
// (e.g. for workspace routes that are always client-rendered).
if (rootElement.childNodes.length > 0) {
  hydrateRoot(rootElement, app)
} else {
  createRoot(rootElement).render(app)
}
