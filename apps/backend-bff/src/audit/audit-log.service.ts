import { Injectable, Logger, Optional } from '@nestjs/common';
import { randomUUID } from 'crypto';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { DurableAuditLogRecord } from '../monitoring/entities/observability.entity';
import { AuditLogEntry } from './entities/audit-log.entity';

@Injectable()
export class AuditLogService {
  private readonly logger = new Logger(AuditLogService.name);
  private readonly entries: AuditLogEntry[] = [];
  private readonly maxEntries = 500;

  constructor(
    @Optional()
    @InjectRepository(DurableAuditLogRecord)
    private readonly repository?: Repository<DurableAuditLogRecord>,
  ) {}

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
    if (this.repository) {
      void this.repository
        .save(
          this.repository.create({
            id: entry.id,
            userId: entry.userId ?? null,
            action: entry.action,
            resourceType: entry.resourceType ?? null,
            resourceId: entry.resourceId ?? null,
            result: entry.result,
            metadata: entry.metadata ?? null,
          }),
        )
        .catch((error) =>
          this.logger.warn(
            `Durable audit write failed: ${error instanceof Error ? error.message : String(error)}`,
          ),
        );
    }
    return { ...entry };
  }

  list(limit = 50): AuditLogEntry[] {
    return this.entries
      .slice(0, Math.min(limit, this.maxEntries))
      .map((entry) => ({
        ...entry,
      }));
  }

  private sanitizeMetadata(metadata?: Record<string, unknown>) {
    if (!metadata) {
      return undefined;
    }

    const blocked =
      /(question|answer|prompt|instruction|form|value|file|attachment|image|snippet|content|reasoning|thought|token|secret|password)/i;
    return Object.fromEntries(
      Object.entries(metadata).filter(
        ([key, value]) =>
          !blocked.test(key) &&
          ['string', 'number', 'boolean'].includes(typeof value),
      ),
    );
  }
}
