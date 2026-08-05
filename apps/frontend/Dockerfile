# =============================================================================
# Standalone frontend image — nginx serving the Vite SPA client build.
#
# This image does NOT include SSR.  For full SSR support use the combined
# BFF+Frontend image (apps/backend-bff/Dockerfile) which bundles both the
# NestJS server and the SSR bundle.
#
# Useful for:
#   - Previewing the frontend in isolation
#   - Serving the SPA behind an external API gateway / reverse proxy
# =============================================================================

# ---------------------------------------------------------------------------
# Stage 1 — Build the client bundle
# ---------------------------------------------------------------------------
FROM node:22-alpine AS builder

RUN corepack enable && corepack prepare pnpm@10.0.0 --activate
WORKDIR /monorepo

COPY pnpm-workspace.yaml package.json pnpm-lock.yaml ./
COPY packages/application-domain/ packages/application-domain/
COPY packages/utils/             packages/utils/
COPY apps/frontend/              apps/frontend/

RUN pnpm install --frozen-lockfile
RUN pnpm --filter frontend build

# ---------------------------------------------------------------------------
# Stage 2 — nginx serving static files
# ---------------------------------------------------------------------------
FROM nginx:1.27-alpine AS production

# Remove default nginx config
RUN rm /etc/nginx/conf.d/default.conf

# Copy custom nginx config (SPA fallback)
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Copy built static assets
COPY --from=builder /monorepo/apps/frontend/dist /usr/share/nginx/html

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD wget -qO- http://localhost:80/ || exit 1

CMD ["nginx", "-g", "daemon off;"]
