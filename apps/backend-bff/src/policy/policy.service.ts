import { Injectable, NotFoundException } from '@nestjs/common';
import { PythonBackendClient } from '../python/python-backend.client';
import { PolicyGraph } from './dto/policy-graph.dto';
import {
  PolicyPage,
  PolicyPageListResponse,
  PolicyPageRelations,
} from './dto/policy-page.dto';
import { PolicyPageListQueryDto } from './dto/policy-page-list-query.dto';
import { PolicySourceStatus } from './dto/policy-source-status.dto';
import { PolicyMapper, PythonSourceDocument } from './policy.mapper';

interface PythonDocumentListResponse {
  items?: PythonSourceDocument[];
  total?: number;
}

interface PythonKnowledgeBase {
  id?: string;
  source?: string;
  source_base_url?: string;
  version_label?: string;
  is_active?: boolean;
}

@Injectable()
export class PolicyService {
  constructor(
    private readonly pythonBackend: PythonBackendClient,
    private readonly mapper: PolicyMapper,
  ) {}

  async listPages(query: PolicyPageListQueryDto = {}): Promise<PolicyPageListResponse> {
    const limit = query.limit ?? 20;
    const offset = query.offset ?? 0;
    const response = await this.pythonBackend.get<PythonDocumentListResponse>(
      '/api/documents',
      {
        skip: offset,
        limit,
        category: query.category,
      },
    );

    return {
      items: (response.items ?? []).map((item) => this.mapper.toPolicyPage(item)),
      total: Number(response.total ?? 0),
      limit,
      offset,
    };
  }

  async getPage(id: string): Promise<PolicyPage> {
    const document = await this.pythonBackend.get<PythonSourceDocument>(
      `/api/documents/${id}`,
    );
    const page = this.mapper.toPolicyPage(document);
    if (!page.id) {
      throw new NotFoundException({
        code: 'policy_page_not_found',
        message: 'Policy page not found',
      });
    }
    return page;
  }

  async getPageRelations(id: string): Promise<PolicyPageRelations> {
    const page = await this.getPage(id);
    const related = await this.listPages({
      category: page.category ?? undefined,
      limit: 20,
      offset: 0,
    });

    return {
      pageId: id,
      parent: page.category
        ? {
            id: `category:${page.category}`,
            title: page.category,
            url: '',
            category: page.category,
          }
        : null,
      children: [],
      related: related.items.filter((item) => item.id !== id),
    };
  }

  async getGraph(): Promise<PolicyGraph> {
    const pages = await this.listPages({ limit: 100, offset: 0 });
    return this.mapper.toGraph(pages.items);
  }

  async getPageByUrl(url: string): Promise<PolicyPage> {
    const pages = await this.listPages({ limit: 100, offset: 0 });
    const normalized = this.normalizeUrl(url);
    const page = pages.items.find((item) => this.normalizeUrl(item.url) === normalized);
    if (!page) {
      throw new NotFoundException({
        code: 'policy_page_not_found',
        message: 'Policy page not found',
      });
    }
    return page;
  }

  async sourceStatus(): Promise<PolicySourceStatus> {
    try {
      const [pages, knowledgeBases] = await Promise.all([
        this.listPages({ limit: 1, offset: 0 }),
        this.pythonBackend.get<PythonKnowledgeBase[]>('/api/knowledge-base'),
      ]);
      const active =
        knowledgeBases.find((item) => item.is_active) ?? knowledgeBases[0] ?? null;

      return {
        source: 'govuk',
        status: pages.total > 0 ? 'available' : 'empty',
        pageCount: pages.total,
        activeKnowledgeBaseId: active?.id ?? null,
        versionLabel: active?.version_label ?? null,
        sourceBaseUrl: active?.source_base_url ?? null,
        lastCheckedAt: new Date().toISOString(),
        note: 'Read-only GOV.UK policy source status. Ordinary users cannot manage knowledge bases.',
      };
    } catch {
      return {
        source: 'govuk',
        status: 'unavailable',
        pageCount: 0,
        activeKnowledgeBaseId: null,
        versionLabel: null,
        sourceBaseUrl: null,
        lastCheckedAt: new Date().toISOString(),
        note: 'Python policy source is unavailable.',
      };
    }
  }

  private normalizeUrl(url: string): string {
    return url.trim().replace(/\/+$/, '').toLowerCase();
  }
}
