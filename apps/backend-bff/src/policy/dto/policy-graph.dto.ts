export interface PolicyGraphNode {
  id: string;
  label: string;
  type: 'category' | 'page';
  category?: string | null;
  url?: string;
}

export interface PolicyGraphEdge {
  id: string;
  source: string;
  target: string;
  relationshipType: 'contains' | 'related';
}

export interface PolicyGraph {
  nodes: PolicyGraphNode[];
  edges: PolicyGraphEdge[];
}
