import { NotFoundException } from '@nestjs/common';
import { PythonBackendClient } from '../python/python-backend.client';
import { PolicyMapper } from './policy.mapper';
import { PolicyService } from './policy.service';

describe('PolicyService', () => {
  let pythonBackend: { get: jest.Mock };
  let service: PolicyService;

  beforeEach(() => {
    pythonBackend = { get: jest.fn() };
    service = new PolicyService(
      pythonBackend as unknown as PythonBackendClient,
      new PolicyMapper(),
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
        },
      ],
    });
    expect(pythonBackend.get).toHaveBeenCalledWith('/api/documents', {
      skip: 5,
      limit: 10,
      category: undefined,
    });
  });

  it('builds a category-to-page graph from policy pages', async () => {
    pythonBackend.get.mockResolvedValue({
      total: 2,
      items: [
        { id: 'a', title: 'A', url: 'https://www.gov.uk/a', category: 'work' },
        { id: 'b', title: 'B', url: 'https://www.gov.uk/b', category: 'study' },
      ],
    });

    const graph = await service.getGraph();

    expect(graph.nodes).toEqual(
      expect.arrayContaining([
        expect.objectContaining({ id: 'category:work', type: 'category' }),
        expect.objectContaining({ id: 'a', type: 'page' }),
      ]),
    );
    expect(graph.edges).toEqual(
      expect.arrayContaining([
        expect.objectContaining({
          source: 'category:work',
          target: 'a',
          relationshipType: 'contains',
        }),
      ]),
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

    await expect(service.getPageByUrl('https://www.gov.uk/missing')).rejects.toBeInstanceOf(
      NotFoundException,
    );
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
