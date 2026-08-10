import { createBrowserRouter } from 'react-router-dom'
import { routes } from './routeConfig'

export { routes } from './routeConfig'

/** Browser-only router; do not import this module from the SSR entry. */
export const router = createBrowserRouter(routes)
