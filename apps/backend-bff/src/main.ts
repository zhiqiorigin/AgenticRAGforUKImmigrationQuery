import { Logger, ValidationPipe } from '@nestjs/common';
import { NestFactory } from '@nestjs/core';
import { json, urlencoded } from 'express';
import helmet from 'helmet';
import { AppModule } from './app.module';
import {
  startOpenTelemetry,
  stopOpenTelemetry,
} from './monitoring/opentelemetry';
import { SsrService } from './ssr';
import * as fs from 'node:fs';
import * as path from 'node:path';

const PUBLIC_SSR_ROUTES = ['/', '/services', '/evaluation', '/cases', '/about'];

async function bootstrap() {
  await startOpenTelemetry();
  const app = await NestFactory.create(AppModule, { bodyParser: false });
  const logger = new Logger('Bootstrap');
  app.enableShutdownHooks();
  app.use(json({ limit: '12mb' }));
  app.use(urlencoded({ extended: true, limit: '12mb' }));
  app.use(
    helmet({
      // The Vite frontend and BFF use different local origins in development.
      // Chat image bytes remain user-authorized by their controller, but the
      // browser must be allowed to render those authorized cross-origin bytes.
      crossOriginResourcePolicy: { policy: 'cross-origin' },
      contentSecurityPolicy: {
        directives: {
          defaultSrc: ["'self'"],
          imgSrc: ["'self'", 'data:', 'https:'],
          styleSrc: ["'self'", "'unsafe-inline'"],
          scriptSrc: ["'self'"],
          connectSrc: ["'self'"],
        },
      },
      crossOriginEmbedderPolicy: false,
    }),
  );

  // ── SSR & static assets (Express level, before NestJS routing) ──────────
  // These are installed on the raw Express instance so they bypass NestJS's
  // global /api prefix, auth guards, and JSON response interceptors.
  const expressApp = app.getHttpAdapter().getInstance();

  if (process.env.NODE_ENV === 'production') {
    const ssrService = app.get(SsrService);

    // SSR routes — one per public page
    for (const publicPath of PUBLIC_SSR_ROUTES) {
      expressApp.get(publicPath, async (_req: any, res: any) => {
        const html = await ssrService.renderPage(publicPath);
        if (html) {
          res.setHeader('Content-Type', 'text/html; charset=utf-8');
          return res.send(html);
        }
        // Fall back to SPA shell
        const fallback = ssrService.getTemplateHtml();
        if (fallback) {
          res.setHeader('Content-Type', 'text/html; charset=utf-8');
          return res.send(fallback);
        }
        res.status(503).send('Service Unavailable');
      });
    }

    // Serve frontend built assets (JS bundles, CSS, images, fonts)
    const frontendDist = path.resolve(__dirname, '../../frontend/dist');
    if (fs.existsSync(frontendDist)) {
      expressApp.use((req: any, res: any, next: any) => {
        // Only handle GET / HEAD requests
        if (req.method !== 'GET' && req.method !== 'HEAD') return next();

        const filePath = path.join(frontendDist, req.path);
        // Basic path-traversal guard
        if (!filePath.startsWith(frontendDist)) return next();

        if (!fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) {
          return next();
        }

        const ext = path.extname(filePath).toLowerCase();
        const mimeTypes: Record<string, string> = {
          '.html': 'text/html',
          '.js': 'text/javascript',
          '.mjs': 'text/javascript',
          '.css': 'text/css',
          '.json': 'application/json',
          '.svg': 'image/svg+xml',
          '.png': 'image/png',
          '.jpg': 'image/jpeg',
          '.ico': 'image/x-icon',
          '.woff2': 'font/woff2',
          '.woff': 'font/woff',
        };
        res.setHeader(
          'Content-Type',
          mimeTypes[ext] ?? 'application/octet-stream',
        );
        res.setHeader('Cache-Control', 'public, max-age=604800, immutable');
        res.sendFile(filePath);
      });
      logger.log(`Serving static files from ${frontendDist}`);
    } else {
      logger.warn(
        `Frontend dist not found at ${frontendDist} — static serving disabled`,
      );
    }

    // SPA fallback — catch-all for workspace routes and unknown paths.
    // Must be registered AFTER specific SSR routes and static middleware.
    expressApp.get('*', (req: any, res: any, next: any) => {
      // Don't intercept API calls
      if (req.path.startsWith('/api/')) return next();

      const ssr = app.get(SsrService);
      const template = ssr.getTemplateHtml();
      if (template) {
        res.setHeader('Content-Type', 'text/html; charset=utf-8');
        return res.send(template);
      }
      next();
    });

    logger.log('SSR routes registered for public pages');
  }

  // ── NestJS API ──────────────────────────────────────────────────────────
  const corsOrigins = (
    process.env.CORS_ORIGINS ?? 'http://localhost:5173,http://127.0.0.1:5173'
  )
    .split(',')
    .map((origin) => origin.trim())
    .filter(Boolean);

  app.setGlobalPrefix('api');
  app.enableCors({
    origin: corsOrigins,
    methods: ['GET', 'HEAD', 'PUT', 'PATCH', 'POST', 'DELETE', 'OPTIONS'],
    allowedHeaders: [
      'Accept',
      'Authorization',
      'Content-Type',
      'X-Request-Id',
      'traceparent',
      'tracestate',
      'X-Agent-Run-Id',
    ],
    exposedHeaders: ['X-Request-Id', 'traceparent'],
  });
  app.useGlobalPipes(
    new ValidationPipe({
      transform: true,
      whitelist: true,
    }),
  );

  await app.listen(process.env.PORT ?? 3000);
  process.once('beforeExit', () => {
    void stopOpenTelemetry();
  });
}

void bootstrap();
