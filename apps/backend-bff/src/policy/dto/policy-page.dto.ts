export interface PolicyPage {
  id: string;
  title: string;
  url: string;
  category?: string | null;
  subcategory?: string | null;
  pageType?: string | null;
  content?: string;
  contentHash?: string;
  createdAt?: string;
  lastCrawledAt?: string;
  lastUpdatedAt?: string;
}

export interface PolicyPageListResponse {
  items: PolicyPage[];
  total: number;
  limit: number;
  offset: number;
}

export interface PolicyPageRelations {
  pageId: string;
  parent: PolicyPage | null;
  children: PolicyPage[];
  related: PolicyPage[];
}
