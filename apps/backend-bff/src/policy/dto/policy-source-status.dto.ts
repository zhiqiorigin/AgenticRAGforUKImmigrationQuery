export interface PolicySourceStatus {
  source: 'govuk';
  status: 'available' | 'empty' | 'unavailable';
  pageCount: number;
  activeKnowledgeBaseId?: string | null;
  versionLabel?: string | null;
  sourceBaseUrl?: string | null;
  lastCheckedAt: string;
  note: string;
}
