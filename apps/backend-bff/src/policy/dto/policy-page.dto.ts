export interface PolicyPage {
  id: string;
  title: string;
  url: string;
  category?: string | null;
  subcategory?: string | null;
  pageType?: string | null;
  contentHash?: string;
  createdAt?: string;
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
