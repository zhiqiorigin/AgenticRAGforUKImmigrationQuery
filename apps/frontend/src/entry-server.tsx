import { renderToString } from 'react-dom/server'
import { StrictMode } from 'react'
import {
  createStaticHandler,
  createStaticRouter,
  StaticRouterProvider,
} from 'react-router-dom'
import { QueryClientProvider } from '@tanstack/react-query'
import { routes } from './routes/router'
import { applicationQueryClient } from './api/applicationQueries'

/**
 * SSR render entry — called by the NestJS BFF to produce the initial HTML for
 * public-facing pages.  Does NOT import CSS or telemetry; the HTML shell
 * (index.html) supplies the stylesheet link.
 */
export async function renderApp(
  url: string,
): Promise<{ html: string; statusCode: number }> {
  // 1. Match the URL against the route config via a static handler.
  const handler = createStaticHandler(routes as any)
  const request = new Request(new URL(url, 'http://localhost').href)
  const context = await handler.query(request)

  // Redirect responses
  if (context instanceof Response) {
    return {
      html: '',
      statusCode: context.status,
    }
  }

  // 2. Build a static router from the matched context.
  const router = createStaticRouter(handler.dataRoutes, context)

  // 3. Render to HTML.
  let html: string
  try {
    html = renderToString(
      <StrictMode>
        <QueryClientProvider client={applicationQueryClient}>
          <StaticRouterProvider
            router={router}
            context={context}
          />
        </QueryClientProvider>
      </StrictMode>,
    )
  } catch (error) {
    // A render error (e.g. a component that unconditionally accesses `window`)
    // should not crash the server — surface it as an empty shell so the client
    // can still boot.
    console.error(
      '[SSR] renderToString failed for %s: %s',
      url,
      error instanceof Error ? error.message : String(error),
    )
    return { html: '', statusCode: 500 }
  }

  return { html, statusCode: 200 }
}
