export interface AuditLogEntry {
  id: string;
  userId?: string;
  action: string;
  resourceType?: string;
  resourceId?: string;
  result: 'success' | 'failure';
  metadata?: Record<string, unknown>;
  createdAt: string;
}
