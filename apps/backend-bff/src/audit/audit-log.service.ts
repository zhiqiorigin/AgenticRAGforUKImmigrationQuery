import { Injectable } from '@nestjs/common';
import { randomUUID } from 'crypto';
import { AuditLogEntry } from './entities/audit-log.entity';

@Injectable()
export class AuditLogService {
  private readonly entries: AuditLogEntry[] = [];
  private readonly maxEntries = 500;

  record(input: Omit<AuditLogEntry, 'id' | 'createdAt'>): AuditLogEntry {
    const entry: AuditLogEntry = {
      id: randomUUID(),
      createdAt: new Date().toISOString(),
      ...input,
      metadata: this.sanitizeMetadata(input.metadata),
    };

    this.entries.unshift(entry);
    if (this.entries.length > this.maxEntries) {
      this.entries.length = this.maxEntries;
    }
    return { ...entry };
  }

  list(limit = 50): AuditLogEntry[] {
    return this.entries.slice(0, Math.min(limit, this.maxEntries)).map((entry) => ({
      ...entry,
    }));
  }

  private sanitizeMetadata(metadata?: Record<string, unknown>) {
    if (!metadata) {
      return undefined;
    }

    const blocked = new Set(['question', 'answer', 'prompt', 'system_prompt', 'token']);
    return Object.fromEntries(
      Object.entries(metadata).filter(([key]) => !blocked.has(key.toLowerCase())),
    );
  }
}
