import { Injectable } from '@nestjs/common';
import { PolicyGraph } from './dto/policy-graph.dto';
import { PolicyPage } from './dto/policy-page.dto';

export interface PythonSourceDocument {
  id?: string;
  title?: string;
  url?: string;
  category?: string | null;
  subcategory?: string | null;
  page_type?: string | null;
  content_hash?: string;
  created_at?: string;
}

@Injectable()
export class PolicyMapper {
  toPolicyPage(document: PythonSourceDocument): PolicyPage {
    return {
      id: String(document.id ?? ''),
      title: String(document.title ?? 'Untitled GOV.UK page'),
      url: String(document.url ?? ''),
      category: document.category ?? null,
      subcategory: document.subcategory ?? null,
      pageType: document.page_type ?? null,
      contentHash: document.content_hash,
      createdAt: document.created_at,
    };
  }

  toGraph(pages: PolicyPage[]): PolicyGraph {
    const nodes = new Map<string, PolicyGraph['nodes'][number]>();
    const edges: PolicyGraph['edges'] = [];

    for (const page of pages) {
      const categoryId = this.categoryNodeId(page.category);
      if (!nodes.has(categoryId)) {
        nodes.set(categoryId, {
          id: categoryId,
          label: page.category || 'Uncategorised',
          type: 'category',
          category: page.category ?? null,
        });
      }

      nodes.set(page.id, {
        id: page.id,
        label: page.title,
        type: 'page',
        category: page.category ?? null,
        url: page.url,
      });
      edges.push({
        id: `${categoryId}->${page.id}`,
        source: categoryId,
        target: page.id,
        relationshipType: 'contains',
      });
    }

    return {
      nodes: [...nodes.values()],
      edges,
    };
  }

  private categoryNodeId(category?: string | null): string {
    return `category:${category || 'uncategorised'}`;
  }
}
