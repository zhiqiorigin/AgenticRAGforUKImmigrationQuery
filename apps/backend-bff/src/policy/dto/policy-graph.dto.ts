export interface PolicyGraphNode {
  id: string;
  label: string;
  type: 'category' | 'page';
  parentId?: string | null;
  category?: string | null;
  url?: string;
  childCount: number;
  depth: number;
}

export interface PolicyGraphEdge {
  id: string;
  source: string;
  target: string;
  relationshipType: 'contains' | 'related';
}

export interface PolicyGraph {
  corpus: {
    knowledgeBaseId?: string | null;
    versionLabel?: string | null;
    totalDocuments: number;
  };
  nodes: PolicyGraphNode[];
  edges: PolicyGraphEdge[];
}

export interface PythonPolicyGraph {
  corpus?: {
    knowledge_base_id?: string | null;
    version_label?: string | null;
    total_documents?: number;
  };
  nodes?: Array<{
    id?: string;
    label?: string;
    type?: 'category' | 'page';
    parent_id?: string | null;
    category?: string | null;
    url?: string | null;
    child_count?: number;
    depth?: number;
  }>;
  edges?: Array<{
    id?: string;
    source?: string;
    target?: string;
    relationship_type?: 'contains' | 'related';
  }>;
}
