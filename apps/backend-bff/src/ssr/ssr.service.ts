import { Injectable, Logger, OnModuleInit } from '@nestjs/common';
import * as fs from 'node:fs';
import * as path from 'node:path';

type SsrRenderResult = { html?: string; statusCode?: number };

@Injectable()
export class SsrService implements OnModuleInit {
  private readonly logger = new Logger(SsrService.name);
  private renderFn:
    | ((url: string) => SsrRenderResult | Promise<SsrRenderResult>)
    | null = null;
  private templateHtml: string | null = null;
  private _available = false;

  async onModuleInit() {
    await this.loadSsrBundle();
  }

  /** Whether the SSR bundle loaded successfully. */
  get available(): boolean {
    return this._available;
  }

  /** The raw index.html template (for SPA fallback). */
  getTemplateHtml(): string | null {
    return this.templateHtml;
  }

  /**
   * Render a URL to a full HTML document.
   * Returns null when SSR is unavailable — the caller should fall back to the SPA shell.
   */
  async renderPage(url: string): Promise<string | null> {
    if (!this.renderFn || !this.templateHtml) {
      return null;
    }

    let result: SsrRenderResult;
    try {
      result = await this.renderFn(url);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : String(err);
      this.logger.error(`SSR render threw for ${url}: ${message}`);
      return null;
    }

    // Non-200 status (e.g. redirect) — skip SSR, fall back to SPA
    if (result.statusCode && result.statusCode !== 200) {
      return null;
    }

    const appHtml = result.html ?? '';

    // Write the server-rendered markup into the #root div of the client-built
    // index.html.  The rest of the template (head with stylesheets, preloads,
    // and the client-entry script tag) is preserved so hydration can proceed.
    const fullHtml = this.templateHtml.replace(
      /<div id="root"><\/div>/,
      `<div id="root">${appHtml}</div>`,
    );

    // Tag the response so it's easy to verify in dev.
    return fullHtml.replace(
      '</head>',
      '  <meta name="x-render-mode" content="ssr" />\n</head>',
    );
  }

  // ── private ────────────────────────────────────────────────────────────

  private async loadSsrBundle() {
    // Only enable SSR in production; in dev the Vite dev server handles assets.
    if (process.env.NODE_ENV !== 'production') {
      this.logger.log('SSR disabled in development (use Vite dev server)');
      return;
    }

    const frontendDist = path.resolve(__dirname, '../../../frontend/dist');
    const serverDist = path.resolve(__dirname, '../../../frontend/dist/server');

    // 1. Load the HTML template produced by the client Vite build.
    const indexHtmlPath = path.join(frontendDist, 'index.html');
    if (!fs.existsSync(indexHtmlPath)) {
      this.logger.warn(`No index.html at ${indexHtmlPath} — SSR disabled`);
      return;
    }
    this.templateHtml = fs.readFileSync(indexHtmlPath, 'utf-8');

    // 2. Load the server bundle.
    const serverEntryPath = path.join(serverDist, 'entry-server.js');
    if (!fs.existsSync(serverEntryPath)) {
      this.logger.warn(`No SSR entry at ${serverEntryPath} — SSR disabled`);
      this.templateHtml = null;
      return;
    }

    try {
      // Dynamic import of the Vite-built ESM bundle from a CJS context.
      const module = await import(serverEntryPath);
      if (typeof module.renderApp === 'function') {
        this.renderFn = module.renderApp;
        this._available = true;
        this.logger.log('SSR bundle loaded');
      } else {
        this.logger.error('SSR entry missing renderApp export');
      }
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : String(err);
      this.logger.error(`Failed to load SSR bundle: ${message}`);
      this.templateHtml = null;
    }
  }
}
