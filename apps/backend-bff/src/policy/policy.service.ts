import { Injectable, NotFoundException } from '@nestjs/common';
import { CacheService } from '../common/cache';
import { PythonBackendClient } from '../python/python-backend.client';
import {
  PolicyGraph,
  PolicyGraphNode,
  PythonPolicyGraph,
} from './dto/policy-graph.dto';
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

const GRAPH_CACHE_KEY = 'graph:bootstrap';
const KB_CACHE_KEY = 'kb:list';
const GRAPH_TTL_MS = 10 * 60 * 1000; // 10 min
const PAGE_TTL_MS = 10 * 60 * 1000; // 10 min
const PAGES_TTL_MS = 5 * 60 * 1000; // 5 min
const KB_TTL_MS = 30 * 60 * 1000; // 30 min

@Injectable()
export class PolicyService {
  constructor(
    private readonly pythonBackend: PythonBackendClient,
    private readonly mapper: PolicyMapper,
    private readonly cache: CacheService,
  ) {}

  async listPages(
    query: PolicyPageListQueryDto = {},
  ): Promise<PolicyPageListResponse> {
    const limit = query.limit ?? 20;
    const offset = query.offset ?? 0;
    const category = query.category ?? 'all';
    const cacheKey = `pages:${offset}:${limit}:${category}`;

    const cached = this.cache.get<PolicyPageListResponse>(cacheKey);
    if (cached) return cached;

    const response = await this.pythonBackend.get<PythonDocumentListResponse>(
      '/api/documents',
      {
        skip: offset,
        limit,
        category: query.category,
      },
    );

    const result: PolicyPageListResponse = {
      items: (response.items ?? []).map((item) =>
        this.mapper.toPolicyPage(item),
      ),
      total: Number(response.total ?? 0),
      limit,
      offset,
    };

    this.cache.set(cacheKey, result, PAGES_TTL_MS);
    return result;
  }

  async getPage(id: string): Promise<PolicyPage> {
    const cacheKey = `page:${id}`;
    const cached = this.cache.get<PolicyPage>(cacheKey);
    if (cached) return cached;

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

    this.cache.set(cacheKey, page, PAGE_TTL_MS);
    return page;
  }

  async getPageRelations(id: string): Promise<PolicyPageRelations> {
    const [, /* page */ graph] = await Promise.all([
      this.getPage(id),
      this.getGraph(),
    ]);
    const node = graph.nodes.find((candidate) => candidate.id === id);
    const parent = node?.parentId
      ? graph.nodes.find((candidate) => candidate.id === node.parentId)
      : undefined;
    const children = graph.nodes.filter(
      (candidate) => candidate.type === 'page' && candidate.parentId === id,
    );
    const siblings = node?.parentId
      ? graph.nodes.filter(
          (candidate) =>
            candidate.type === 'page' &&
            candidate.parentId === node.parentId &&
            candidate.id !== id,
        )
      : [];

    return {
      pageId: id,
      parent: parent ? this.graphNodeToPolicyPage(parent) : null,
      children: children.map((child) => this.graphNodeToPolicyPage(child)),
      related: siblings.map((sibling) => this.graphNodeToPolicyPage(sibling)),
    };
  }

  async getGraph(): Promise<PolicyGraph> {
    const cached = this.cache.get<PolicyGraph>(GRAPH_CACHE_KEY);
    if (cached) return cached;

    const graph = await this.pythonBackend.get<PythonPolicyGraph>(
      '/api/policy-graph/bootstrap',
    );
    const result = this.mapper.toGraph(graph);

    this.cache.set(GRAPH_CACHE_KEY, result, GRAPH_TTL_MS);
    return result;
  }

  async getPageByUrl(url: string): Promise<PolicyPage> {
    const pages = await this.listPages({ limit: 100, offset: 0 });
    const normalized = this.normalizeUrl(url);
    const page = pages.items.find(
      (item) => this.normalizeUrl(item.url) === normalized,
    );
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
      const cachedKb = this.cache.get<PythonKnowledgeBase[]>(KB_CACHE_KEY);
      const [pages, knowledgeBases] = await Promise.all([
        this.listPages({ limit: 1, offset: 0 }),
        cachedKb
          ? Promise.resolve(cachedKb)
          : this.pythonBackend.get<PythonKnowledgeBase[]>(
              '/api/knowledge-base',
            ),
      ]);

      if (!cachedKb) {
        this.cache.set(KB_CACHE_KEY, knowledgeBases, KB_TTL_MS);
      }

      const active =
        knowledgeBases.find((item) => item.is_active) ??
        knowledgeBases[0] ??
        null;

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

  private graphNodeToPolicyPage(node: PolicyGraphNode): PolicyPage {
    return {
      id: node.id,
      title: node.label,
      url: node.url ?? '',
      category: node.category ?? null,
      subcategory: null,
      pageType: node.type === 'category' ? 'topic' : 'guidance',
    };
  }
}
