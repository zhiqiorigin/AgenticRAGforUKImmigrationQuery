# =============================================================================
# Stage 1 — Monorepo builder
# Builds the frontend (client + SSR) and the NestJS BFF in one shot so the
# BFF can import the frontend SSR bundle at runtime (see ssr.service.ts).
# =============================================================================
FROM node:22-alpine AS builder

RUN corepack enable && corepack prepare pnpm@10.0.0 --activate
WORKDIR /monorepo

# -------------------------------------------------------------------------
# 1. Copy workspace definition & lockfile (cacheable whenever deps change)
# -------------------------------------------------------------------------
COPY pnpm-workspace.yaml package.json pnpm-lock.yaml ./

# -------------------------------------------------------------------------
# 2. Copy workspace packages (source — needed for workspace:* resolution)
# -------------------------------------------------------------------------
COPY packages/application-domain/ packages/application-domain/
COPY packages/utils/             packages/utils/
COPY packages/doc-parser/        packages/doc-parser/

# -------------------------------------------------------------------------
# 3. Copy app sources
# -------------------------------------------------------------------------
COPY apps/frontend/    apps/frontend/
COPY apps/backend-bff/ apps/backend-bff/

# -------------------------------------------------------------------------
# 4. Install ALL dependencies (dev + prod) so builds succeed
# -------------------------------------------------------------------------
RUN pnpm install --frozen-lockfile

# -------------------------------------------------------------------------
# 5. Build frontend — client bundle + SSR server bundle
# -------------------------------------------------------------------------
RUN pnpm --filter frontend build \
    && pnpm --filter frontend build:server

# -------------------------------------------------------------------------
# 6. Build NestJS BFF
# -------------------------------------------------------------------------
RUN pnpm --filter backend build

# =============================================================================
# Stage 2 — Production runtime
# =============================================================================
FROM node:22-alpine AS production

WORKDIR /app

# -------------------------------------------------------------------------
# Copy BFF built artifacts
# -------------------------------------------------------------------------
COPY --from=builder /monorepo/apps/backend-bff/dist       ./dist
COPY --from=builder /monorepo/apps/backend-bff/package.json ./

# -------------------------------------------------------------------------
# Copy frontend dist for SSR + static asset serving.
# The SSR service resolves __dirname + '../../../frontend/dist'
#   __dirname = /app/dist  →  /frontend/dist
# -------------------------------------------------------------------------
COPY --from=builder /monorepo/apps/frontend/dist /frontend/dist

# -------------------------------------------------------------------------
# Copy pnpm node_modules — must preserve the hoisted .pnpm/ store and
# workspace symlinks so that workspace:* packages resolve at runtime.
# -------------------------------------------------------------------------
COPY --from=builder /monorepo/node_modules                ./node_modules
COPY --from=builder /monorepo/apps/backend-bff/node_modules ./node_modules
COPY --from=builder /monorepo/package.json                ./package.json
COPY --from=builder /monorepo/pnpm-workspace.yaml         ./pnpm-workspace.yaml

# Workspace packages (needed at runtime by BFF)
COPY --from=builder /monorepo/packages/application-domain ./packages/application-domain
COPY --from=builder /monorepo/packages/utils              ./packages/utils
COPY --from=builder /monorepo/packages/doc-parser         ./packages/doc-parser

# -------------------------------------------------------------------------
# Create runtime directories
# -------------------------------------------------------------------------
RUN mkdir -p data/application-files uploads

# -------------------------------------------------------------------------
# Run as non-root
# -------------------------------------------------------------------------
RUN addgroup -S appuser && adduser -S appuser -G appuser \
    && chown -R appuser:appuser /app /frontend
USER appuser

ENV NODE_ENV=production
ENV PORT=3001

EXPOSE 3001

HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD wget -qO- http://localhost:3001/api/health || exit 1

CMD ["node", "dist/main.js"]
