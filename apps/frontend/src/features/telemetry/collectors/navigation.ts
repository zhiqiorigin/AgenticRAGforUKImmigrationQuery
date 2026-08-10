import type { TelemetryClient } from '../core'
import { normalizeRoute } from '../privacy'

type RouterLike = { subscribe(listener: (state: { location: { pathname: string } }) => void): () => void }
const ALLOWED_HASH_ANCHORS = new Set(['evidence', 'materials'])

export function startNavigationCollector(telemetry: TelemetryClient, router: RouterLike) {
  let previousRoute = normalizeRoute(window.location.pathname)
  router.subscribe((state) => {
    const route = normalizeRoute(state.location.pathname)
    if (route === previousRoute) return
    telemetry.track('navigation.changed', { route, source: previousRoute, navigationType: 'router' })
    previousRoute = route
  })
  window.addEventListener('hashchange', () => {
    const anchor = window.location.hash.slice(1)
    if (!ALLOWED_HASH_ANCHORS.has(anchor)) return
    telemetry.track('navigation.changed', {
      route: normalizeRoute(window.location.pathname), source: anchor, navigationType: 'hash',
    })
  })
}
