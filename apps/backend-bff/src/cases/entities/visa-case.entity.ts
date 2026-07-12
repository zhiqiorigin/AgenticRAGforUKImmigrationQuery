export type VisaCaseStatus = 'active' | 'archived';

export interface VisaCase {
  id: string;
  userId: string;
  title: string;
  status: VisaCaseStatus;
  route?: string;
  nationality?: string;
  location?: string;
  stage?: string;
  dependants?: number;
  knownFacts: Record<string, unknown>;
  missingFacts: string[];
  createdAt: string;
  updatedAt: string;
  archivedAt?: string | null;
}
