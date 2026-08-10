import { Injectable } from '@nestjs/common';
import { PolicyGraph, PythonPolicyGraph } from './dto/policy-graph.dto';
import { PolicyPage } from './dto/policy-page.dto';

export interface PythonSourceDocument {
  id?: string;
  title?: string;
  url?: string;
  category?: string | null;
  subcategory?: string | null;
  page_type?: string | null;
  content?: string;
  content_hash?: string;
  created_at?: string;
  last_crawled_at?: string;
  last_updated_at?: string;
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
      ...(document.content ? { content: document.content } : {}),
      contentHash: document.content_hash,
      createdAt: document.created_at,
      lastCrawledAt: document.last_crawled_at,
      lastUpdatedAt: document.last_updated_at,
    };
  }

  toGraph(input: PythonPolicyGraph): PolicyGraph {
    return {
      corpus: {
        knowledgeBaseId: input.corpus?.knowledge_base_id ?? null,
        versionLabel: input.corpus?.version_label ?? null,
        totalDocuments: Number(input.corpus?.total_documents ?? 0),
      },
      nodes: (input.nodes ?? []).flatMap((node) => {
        if (!node.id || !node.label || !node.type) {
          return [];
        }
        return [
          {
            id: node.id,
            label: node.label,
            type: node.type,
            parentId: node.parent_id ?? null,
            category: node.category ?? null,
            ...(node.url ? { url: node.url } : {}),
            childCount: Number(node.child_count ?? 0),
            depth: Number(node.depth ?? 1),
          },
        ];
      }),
      edges: (input.edges ?? []).flatMap((edge) => {
        if (
          !edge.id ||
          !edge.source ||
          !edge.target ||
          !edge.relationship_type
        ) {
          return [];
        }
        return [
          {
            id: edge.id,
            source: edge.source,
            target: edge.target,
            relationshipType: edge.relationship_type,
          },
        ];
      }),
    };
  }
}
