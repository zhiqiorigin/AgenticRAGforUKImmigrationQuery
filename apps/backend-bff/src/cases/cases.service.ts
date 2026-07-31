import {
  Inject,
  Injectable,
  NotFoundException,
  Optional,
} from '@nestjs/common';
import { randomUUID } from 'crypto';
import { CasesRepository } from './cases.repository';
import type { CasesPersistence } from './cases.repository';
import { CreateCaseDto } from './dto/create-case.dto';
import { CaseListQueryDto } from './dto/case-list-query.dto';
import { UpdateCaseDto } from './dto/update-case.dto';
import {
  VisaCase,
  VisaCaseRecord,
} from './entities/visa-case.entity';

@Injectable()
export class CasesService {
  private readonly repository: CasesPersistence;

  constructor(
    @Optional()
    @Inject(CasesRepository)
    repository?: CasesPersistence,
  ) {
    this.repository = repository ?? new InMemoryCasesPersistence();
  }

  async create(userId: string, input: CreateCaseDto = {}): Promise<VisaCase> {
    const id = randomUUID();
    const workflow = this.normalizeWorkflow(input.workflow, id);
    const record = this.repository.create({
      id,
      userId,
      title: input.title?.trim() || this.defaultTitle(input),
      status: 'active',
      route: input.route ?? null,
      nationality: input.nationality ?? null,
      location: input.location ?? null,
      stage: input.stage ?? null,
      dependants: input.dependants ?? null,
      knownFacts: this.buildKnownFacts(input),
      missingFacts: [],
      workflow,
      workflowVersion: this.workflowVersion(workflow),
      archivedAt: null,
    });
    const saved = await this.repository.save(record);
    await this.recordWorkflow(saved, 'create');
    return this.toVisaCase(saved);
  }

  async list(userId: string, query: CaseListQueryDto = {}) {
    const status = query.status ?? 'active';
    const limit = query.limit ?? 20;
    const offset = query.offset ?? 0;
    const [records, total] = await this.repository.list(
      userId,
      status,
      limit,
      offset,
    );
    return {
      items: records.map((record) => this.toVisaCase(record)),
      total,
      limit,
      offset,
    };
  }

  async getForUser(userId: string, caseId: string): Promise<VisaCase> {
    const record = await this.getRecord(userId, caseId);
    return this.toVisaCase(record);
  }

  async update(
    userId: string,
    caseId: string,
    input: UpdateCaseDto,
  ): Promise<VisaCase> {
    const existing = await this.getRecord(userId, caseId);
    const workflow =
      input.workflow === undefined
        ? existing.workflow
        : this.normalizeWorkflow(input.workflow, caseId);
    existing.title = input.title?.trim() || existing.title;
    existing.status = input.status ?? existing.status;
    existing.route = input.route ?? existing.route;
    existing.nationality = input.nationality ?? existing.nationality;
    existing.location = input.location ?? existing.location;
    existing.stage = input.stage ?? existing.stage;
    existing.dependants = input.dependants ?? existing.dependants;
    existing.knownFacts = this.buildKnownFacts({
      route: input.route ?? existing.route ?? undefined,
      nationality: input.nationality ?? existing.nationality ?? undefined,
      location: input.location ?? existing.location ?? undefined,
      stage: input.stage ?? existing.stage ?? undefined,
      dependants: input.dependants ?? existing.dependants ?? undefined,
      knownFacts: input.knownFacts ?? existing.knownFacts,
    });
    existing.workflow = workflow;
    existing.workflowVersion = this.workflowVersion(
      workflow,
      existing.workflowVersion,
    );
    if (input.status === 'archived') existing.archivedAt = new Date();
    if (input.status === 'active') existing.archivedAt = null;

    const saved = await this.repository.save(existing);
    await this.recordWorkflow(saved, 'user_update');
    return this.toVisaCase(saved);
  }

  async mergeAgentState(
    userId: string,
    caseId: string,
    input: {
      knownFacts?: Record<string, unknown>;
      missingFacts?: string[];
    },
  ): Promise<VisaCase> {
    const existing = await this.getRecord(userId, caseId);
    existing.knownFacts = {
      ...existing.knownFacts,
      ...(input.knownFacts ?? {}),
    };
    existing.missingFacts = input.missingFacts ?? existing.missingFacts;
    return this.toVisaCase(await this.repository.save(existing));
  }

  async deletePermanently(userId: string, caseId: string) {
    await this.getRecord(userId, caseId);
    await this.repository.deleteOwned(userId, caseId);
    return { deleted: true, caseId };
  }

  private async getRecord(userId: string, caseId: string) {
    const record = await this.repository.findOwned(userId, caseId);
    if (!record) {
      throw new NotFoundException({
        code: 'case_not_found',
        message: 'Case not found',
      });
    }
    return record;
  }

  private async recordWorkflow(record: VisaCaseRecord, source: string) {
    if (!record.workflow) return;
    await this.repository.saveWorkflowVersion(
      record.userId,
      record.id,
      record.workflowVersion,
      record.workflow,
      source,
    );
  }

  private normalizeWorkflow(
    value: Record<string, unknown> | undefined,
    caseId: string,
  ) {
    if (!value) return null;
    return {
      ...value,
      id: caseId,
      updatedAt: new Date().toISOString(),
    };
  }

  private workflowVersion(
    workflow: Record<string, unknown> | null,
    fallback = 1,
  ) {
    const version = Number(workflow?.version);
    return Number.isInteger(version) && version > 0 ? version : fallback;
  }

  private defaultTitle(input: CreateCaseDto): string {
    return input.route ? `${input.route} case` : 'Visa case';
  }

  private buildKnownFacts(input: CreateCaseDto): Record<string, unknown> {
    return {
      ...(input.knownFacts ?? {}),
      ...(input.route ? { route: input.route } : {}),
      ...(input.nationality ? { nationality: input.nationality } : {}),
      ...(input.location ? { location: input.location } : {}),
      ...(input.stage ? { stage: input.stage } : {}),
      ...(input.dependants !== undefined ? { dependants: input.dependants } : {}),
    };
  }

  private toVisaCase(record: VisaCaseRecord): VisaCase {
    return {
      id: record.id,
      userId: record.userId,
      title: record.title,
      status: record.status,
      route: record.route ?? undefined,
      nationality: record.nationality ?? undefined,
      location: record.location ?? undefined,
      stage: record.stage ?? undefined,
      dependants: record.dependants ?? undefined,
      knownFacts: record.knownFacts,
      missingFacts: record.missingFacts,
      workflow: record.workflow ?? undefined,
      workflowVersion: record.workflowVersion,
      createdAt: record.createdAt.toISOString(),
      updatedAt: record.updatedAt.toISOString(),
      archivedAt: record.archivedAt?.toISOString() ?? null,
    };
  }
}

class InMemoryCasesPersistence implements CasesPersistence {
  private readonly records = new Map<string, VisaCaseRecord>();

  create(values: Partial<VisaCaseRecord>) {
    const now = new Date();
    return Object.assign(new VisaCaseRecord(), {
      createdAt: now,
      updatedAt: now,
      ...values,
    });
  }

  async save(record: VisaCaseRecord) {
    record.updatedAt = new Date();
    this.records.set(record.id, record);
    return record;
  }

  async findOwned(userId: string, caseId: string) {
    const record = this.records.get(caseId);
    return record?.userId === userId ? record : null;
  }

  async list(
    userId: string,
    status: VisaCaseRecord['status'],
    limit: number,
    offset: number,
  ): Promise<[VisaCaseRecord[], number]> {
    const records = [...this.records.values()]
      .filter((record) => record.userId === userId && record.status === status)
      .sort((a, b) => b.updatedAt.getTime() - a.updatedAt.getTime());
    return [records.slice(offset, offset + limit), records.length];
  }

  async deleteOwned(userId: string, caseId: string) {
    const record = this.records.get(caseId);
    if (record?.userId === userId) this.records.delete(caseId);
  }

  async saveWorkflowVersion() {}
}
