import { isRouteErrorResponse, useRouteError } from 'react-router-dom'
import { useEffect } from 'react'
import { emitTelemetry, normalizeRoute } from '../features/telemetry'

export function ErrorBoundary() {
  const error = useRouteError()
  const message = isRouteErrorResponse(error)
    ? `${error.status} ${error.statusText}`
    : error instanceof Error
      ? error.message
      : 'Something went wrong'

  useEffect(() => {
    emitTelemetry('route.error', { route: normalizeRoute(window.location.pathname), errorType: isRouteErrorResponse(error) ? String(error.status) : error instanceof Error ? error.name : 'unknown' })
  }, [error])

  return (
    <main className="empty-state">
      <h1>Page unavailable</h1>
      <p>{message}</p>
    </main>
  )
}
