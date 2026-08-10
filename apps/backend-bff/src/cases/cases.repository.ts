import { Injectable } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { randomUUID } from 'crypto';
import { Repository } from 'typeorm';
import { ApplicationWorkflowVersionRecord } from './entities/application-workflow-version.entity';
import { VisaCaseRecord } from './entities/visa-case.entity';

export interface CasesPersistence {
  create(values: Partial<VisaCaseRecord>): VisaCaseRecord;
  save(record: VisaCaseRecord): Promise<VisaCaseRecord>;
  findOwned(userId: string, caseId: string): Promise<VisaCaseRecord | null>;
  list(
    userId: string,
    status: VisaCaseRecord['status'],
    limit: number,
    offset: number,
  ): Promise<[VisaCaseRecord[], number]>;
  deleteOwned(userId: string, caseId: string): Promise<unknown>;
  saveWorkflowVersion(
    userId: string,
    caseId: string,
    version: number,
    snapshot: Record<string, unknown>,
    source: string,
  ): Promise<void>;
  saveFormDataRevision(
    userId: string,
    caseId: string,
    baseApplicationRevision: number,
    nextApplicationRevision: number,
    workflow: Record<string, unknown>,
    fieldRevisions: Record<string, number>,
  ): Promise<VisaCaseRecord | null>;
}

@Injectable()
export class CasesRepository implements CasesPersistence {
  constructor(
    @InjectRepository(VisaCaseRecord)
    private readonly cases: Repository<VisaCaseRecord>,
    @InjectRepository(ApplicationWorkflowVersionRecord)
    private readonly versions: Repository<ApplicationWorkflowVersionRecord>,
  ) {}

  create(values: Partial<VisaCaseRecord>) {
    return this.cases.create(values);
  }

  save(record: VisaCaseRecord) {
    return this.cases.save(record);
  }

  findOwned(userId: string, caseId: string) {
    return this.cases.findOne({ where: { id: caseId, userId } });
  }

  findById(caseId: string) {
    return this.cases.findOne({ where: { id: caseId } });
  }

  list(
    userId: string,
    status: VisaCaseRecord['status'],
    limit: number,
    offset: number,
  ) {
    return this.cases.findAndCount({
      where: { userId, status },
      order: { updatedAt: 'DESC' },
      take: limit,
      skip: offset,
    });
  }

  deleteOwned(userId: string, caseId: string) {
    return this.cases.delete({ id: caseId, userId });
  }

  async importLegacy(values: Array<Partial<VisaCaseRecord> & { id: string }>) {
    let imported = 0;
    for (const value of values) {
      if (await this.cases.exists({ where: { id: value.id } })) continue;
      await this.cases.save(
        this.cases.create({
          ...value,
          route: value.route ?? null,
          nationality: value.nationality ?? null,
          location: value.location ?? null,
          stage: value.stage ?? null,
          dependants: value.dependants ?? null,
          workflow: value.workflow ?? null,
          workflowVersion: value.workflowVersion ?? 1,
          applicationRevision:
            value.applicationRevision ?? value.workflowVersion ?? 1,
          applicationVersion:
            value.applicationVersion ?? value.workflowVersion ?? 1,
          fieldRevisions: value.fieldRevisions ?? {},
          archivedAt: value.archivedAt ? new Date(value.archivedAt) : null,
          createdAt: value.createdAt ? new Date(value.createdAt) : undefined,
          updatedAt: value.updatedAt ? new Date(value.updatedAt) : undefined,
        }),
      );
      imported += 1;
    }
    return imported;
  }

  async saveWorkflowVersion(
    userId: string,
    caseId: string,
    version: number,
    snapshot: Record<string, unknown>,
    source: string,
  ) {
    const exists = await this.versions.exists({ where: { caseId, version } });
    if (exists) return;
    await this.versions.save(
      this.versions.create({
        id: randomUUID(),
        userId,
        caseId,
        version,
        snapshot,
        source,
        summary:
          typeof snapshot.changeSummary === 'string'
            ? snapshot.changeSummary.slice(0, 255)
            : null,
      }),
    );
  }

  async saveFormDataRevision(
    userId: string,
    caseId: string,
    baseApplicationRevision: number,
    nextApplicationRevision: number,
    workflow: Record<string, unknown>,
    fieldRevisions: Record<string, number>,
  ) {
    return this.cases.manager.transaction(async (manager) => {
      const update = await manager
        .createQueryBuilder()
        .update(VisaCaseRecord)
        .set({
          workflow: () => 'CAST(:workflow AS jsonb)',
          applicationRevision: nextApplicationRevision,
          fieldRevisions: () => 'CAST(:fieldRevisions AS jsonb)',
        })
        .where('id = :caseId', { caseId })
        .andWhere('user_id = :userId', { userId })
        .andWhere('application_revision = :baseApplicationRevision', {
          baseApplicationRevision,
        })
        .setParameter('workflow', JSON.stringify(workflow))
        .setParameter('fieldRevisions', JSON.stringify(fieldRevisions))
        .execute();
      if (update.affected !== 1) return null;
      return manager.findOneByOrFail(VisaCaseRecord, { id: caseId, userId });
    });
  }
}
