import { NotFoundException } from '@nestjs/common';
import { CacheService } from '../common/cache';
import { PythonBackendClient } from '../python/python-backend.client';
import { PolicyMapper } from './policy.mapper';
import { PolicyService } from './policy.service';

function mockCache(): CacheService {
  const store = new Map<string, unknown>();
  return {
    get: jest.fn((key: string) => store.get(key)),
    set: jest.fn((key: string, value: unknown) => {
      store.set(key, value);
    }),
    del: jest.fn(),
    clear: jest.fn(),
    stats: jest.fn(() => ({
      hits: 0,
      misses: 0,
      sets: 0,
      evictions: 0,
      size: 0,
      maxSize: 1000,
    })),
    keys: jest.fn(() => []),
    enabled: true,
  } as unknown as CacheService;
}

describe('PolicyService', () => {
  let pythonBackend: { get: jest.Mock };
  let service: PolicyService;

  beforeEach(() => {
    pythonBackend = { get: jest.fn() };
    service = new PolicyService(
      pythonBackend as unknown as PythonBackendClient,
      new PolicyMapper(),
      mockCache(),
    );
  });

  it('maps Python source documents into policy pages', async () => {
    pythonBackend.get.mockResolvedValue({
      total: 1,
      items: [
        {
          id: 'page-1',
          title: 'Skilled Worker visa',
          url: 'https://www.gov.uk/skilled-worker-visa',
          category: 'work',
          subcategory: 'sponsored work',
          page_type: 'guide',
          content_hash: 'abc',
          last_crawled_at: '2026-01-02T00:00:00Z',
          last_updated_at: '2026-01-03T00:00:00Z',
          created_at: '2026-01-01T00:00:00Z',
        },
      ],
    });

    await expect(service.listPages({ limit: 10, offset: 5 })).resolves.toEqual({
      total: 1,
      limit: 10,
      offset: 5,
      items: [
        {
          id: 'page-1',
          title: 'Skilled Worker visa',
          url: 'https://www.gov.uk/skilled-worker-visa',
          category: 'work',
          subcategory: 'sponsored work',
          pageType: 'guide',
          contentHash: 'abc',
          createdAt: '2026-01-01T00:00:00Z',
          lastCrawledAt: '2026-01-02T00:00:00Z',
          lastUpdatedAt: '2026-01-03T00:00:00Z',
        },
      ],
    });
    expect(pythonBackend.get).toHaveBeenCalledWith('/api/documents', {
      skip: 5,
      limit: 10,
      category: undefined,
    });
  });

  it('preserves GOV.UK content on a single policy page detail', async () => {
    pythonBackend.get.mockResolvedValue({
      id: 'page-1',
      title: 'Student visa documents',
      url: 'https://www.gov.uk/student-visa/documents-you-must-provide',
      category: 'student-visas',
      page_type: 'guide',
      content:
        '## What you need\\n\\nYou must provide a passport and your CAS.',
      content_hash: 'detail-hash',
    });

    await expect(service.getPage('page-1')).resolves.toMatchObject({
      id: 'page-1',
      content:
        '## What you need\\n\\nYou must provide a passport and your CAS.',
    });
    expect(pythonBackend.get).toHaveBeenCalledWith('/api/documents/page-1');
  });

  it('proxies the complete Python policy graph and preserves hierarchy', async () => {
    pythonBackend.get.mockResolvedValue({
      corpus: {
        knowledge_base_id: 'kb-1',
        version_label: 'v1',
        total_documents: 479,
      },
      nodes: [
        {
          id: 'category:work-visas',
          label: 'Work in the UK',
          type: 'category',
          category: 'work-visas',
          child_count: 1,
          depth: 1,
        },
        {
          id: 'a',
          label: 'Skilled Worker visa',
          type: 'page',
          parent_id: 'category:work-visas',
          category: 'work-visas',
          url: 'https://www.gov.uk/skilled-worker-visa',
          child_count: 1,
          depth: 2,
        },
        {
          id: 'b',
          label: 'Documents',
          type: 'page',
          parent_id: 'a',
          category: 'work-visas',
          url: 'https://www.gov.uk/skilled-worker-visa/documents-you-must-provide',
          child_count: 0,
          depth: 3,
        },
      ],
      edges: [
        {
          id: 'category:work-visas->a',
          source: 'category:work-visas',
          target: 'a',
          relationship_type: 'contains',
        },
        {
          id: 'a->b',
          source: 'a',
          target: 'b',
          relationship_type: 'contains',
        },
      ],
    });

    const graph = await service.getGraph();

    expect(graph.corpus.totalDocuments).toBe(479);
    expect(graph.nodes).toContainEqual(
      expect.objectContaining({ id: 'b', parentId: 'a', depth: 3 }),
    );
    expect(graph.edges).toEqual(
      expect.arrayContaining([
        expect.objectContaining({
          source: 'category:work-visas',
          target: 'a',
          relationshipType: 'contains',
        }),
      ]),
    );
    expect(pythonBackend.get).toHaveBeenCalledWith(
      '/api/policy-graph/bootstrap',
    );
  });

  it('looks up a policy page by GOV.UK URL', async () => {
    pythonBackend.get.mockResolvedValue({
      total: 1,
      items: [
        {
          id: 'page-1',
          title: 'Skilled Worker visa',
          url: 'https://www.gov.uk/skilled-worker-visa',
        },
      ],
    });

    await expect(
      service.getPageByUrl('https://www.gov.uk/skilled-worker-visa/'),
    ).resolves.toMatchObject({ id: 'page-1' });
  });

  it('returns not found when no page matches a GOV.UK URL', async () => {
    pythonBackend.get.mockResolvedValue({ total: 0, items: [] });

    await expect(
      service.getPageByUrl('https://www.gov.uk/missing'),
    ).rejects.toBeInstanceOf(NotFoundException);
  });

  it('returns read-only source status from documents and knowledge base state', async () => {
    pythonBackend.get
      .mockResolvedValueOnce({ total: 12, items: [] })
      .mockResolvedValueOnce([
        {
          id: 'kb-1',
          is_active: true,
          version_label: 'govuk_current',
          source_base_url: 'https://www.gov.uk/browse/visas-immigration',
        },
      ]);

    await expect(service.sourceStatus()).resolves.toMatchObject({
      source: 'govuk',
      status: 'available',
      pageCount: 12,
      activeKnowledgeBaseId: 'kb-1',
      versionLabel: 'govuk_current',
    });
  });
});
