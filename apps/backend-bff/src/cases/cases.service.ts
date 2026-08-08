import {
  ApplicationDomainError,
  canonicalTemplateId,
  defaultFieldOptions,
  resolveTemplateIdentity,
  validateValueChanges,
  type ApplicationFieldDescriptor,
} from '@ukimmigrationcompass/application-domain';
import {
  BadRequestException,
  ConflictException,
  Inject,
  Injectable,
  NotFoundException,
  Optional,
} from '@nestjs/common';
import { randomUUID } from 'crypto';
import { CacheService } from '../common/cache';
import type { TrustedApplicationSnapshot } from './application-proposals.service';
import { CasesRepository } from './cases.repository';
import type { CasesPersistence } from './cases.repository';
import { CreateCaseDto } from './dto/create-case.dto';
import { CaseListQueryDto } from './dto/case-list-query.dto';
import { UpdateCaseDto } from './dto/update-case.dto';
import {
  ApplicationFormDataV1,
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
    private readonly cache?: CacheService,
  ) {
    this.repository = repository ?? new InMemoryCasesPersistence();
  }

  async create(userId: string, input: CreateCaseDto = {}): Promise<VisaCase> {
    const id = randomUUID();
    const workflow = this.normalizeWorkflow(input.workflow, id);
    if (workflow) workflow.version = 1;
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
      workflowVersion: 1,
      applicationRevision: 1,
      applicationVersion: 1,
      fieldRevisions: this.initialFieldRevisions(workflow, 1),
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

  async getFormData(
    userId: string,
    caseId: string,
  ): Promise<ApplicationFormDataV1> {
    return this.toApplicationFormData(await this.getRecord(userId, caseId));
  }

  async buildAgentRuntimeBundle(
    userId: string,
    input: { boundCaseId?: string; activeCaseId?: string } = {},
  ): Promise<{
    publicBundle: Record<string, unknown>;
    trustedSnapshots: Record<string, TrustedApplicationSnapshot>;
  }> {
    const cacheKey = `agent-rt:${userId}`;
    const cached =
      this.cache?.get<ReturnType<typeof this.buildAgentRuntimeBundle>>(
        cacheKey,
      );
    if (cached) return cached;

    const limit = 20;
    const [listed, total] = await this.repository.list(
      userId,
      'active',
      limit,
      0,
    );
    const records = [...listed];
    for (const caseId of [input.boundCaseId, input.activeCaseId]) {
      if (!caseId || records.some((record) => record.id === caseId)) continue;
      const record = await this.repository.findOwned(userId, caseId);
      if (record?.status === 'active') records.unshift(record);
    }
    const selected = records.slice(0, limit);
    const issuedAt = new Date();
    const expiresAt = new Date(issuedAt.getTime() + 5 * 60 * 1000);
    const trustedSnapshots: Record<string, TrustedApplicationSnapshot> = {};
    const caseRefById = new Map<string, string>();
    for (const record of selected) {
      const caseRef = `case_${randomUUID()}`;
      caseRefById.set(record.id, caseRef);
      const workflow = record.workflow;
      if (!workflow || typeof workflow.templateId !== 'string') continue;
      const boundedFields = this.boundedFieldsForAgent(workflow);
      trustedSnapshots[caseRef] = {
        caseRef,
        caseId: record.id,
        applicationRevision: record.applicationRevision,
        applicationVersion: record.applicationVersion,
        templateId: canonicalTemplateId(workflow.templateId),
        templateVersion: Number(workflow.templateVersion),
        fieldRevisions: { ...record.fieldRevisions },
        values: boundedFields.values,
        fields: boundedFields.fields,
        fieldsTruncated: boundedFields.truncated,
      };
    }
    const portfolio = selected.map((record) => ({
      caseRef: caseRefById.get(record.id),
      title: record.title,
      route: record.route,
      stage: record.stage,
      status: record.status,
      updatedAt: record.updatedAt.toISOString(),
    }));
    const snapshotsByCaseRef = Object.fromEntries(
      Object.values(trustedSnapshots).map((snapshot) => {
        const record = selected.find((item) => item.id === snapshot.caseId)!;
        const workflow = record.workflow ?? {};
        return [
          snapshot.caseRef,
          {
            caseRef: snapshot.caseRef,
            applicationRevision: snapshot.applicationRevision,
            applicationVersion: snapshot.applicationVersion,
            templateId: snapshot.templateId,
            templateVersion: snapshot.templateVersion,
            title: record.title,
            route: record.route,
            stage: record.stage,
            status: record.status,
            fields: snapshot.fields.map((field) => ({
              ...field,
              value: snapshot.values[field.id] ?? null,
            })),
            fieldsTruncated: snapshot.fieldsTruncated,
            progress:
              workflow.flowProgress &&
              typeof workflow.flowProgress === 'object' &&
              !Array.isArray(workflow.flowProgress) &&
              Array.isArray(
                (workflow.flowProgress as Record<string, unknown>).steps,
              )
                ? (
                    (workflow.flowProgress as Record<string, unknown>)
                      .steps as unknown[]
                  ).slice(0, 30)
                : Array.isArray(workflow.steps)
                  ? workflow.steps.slice(0, 30)
                  : [],
            materials: Array.isArray(workflow.materials)
              ? workflow.materials.slice(0, 50)
              : [],
          },
        ];
      }),
    );
    const result = {
      publicBundle: {
        schemaVersion: 'application-runtime.v1',
        issuedAt: issuedAt.toISOString(),
        expiresAt: expiresAt.toISOString(),
        portfolio,
        total,
        hasMore: total > limit,
        selectionRequired: total > limit,
        boundCaseRef: input.boundCaseId
          ? caseRefById.get(input.boundCaseId)
          : undefined,
        activeCaseRef: input.activeCaseId
          ? caseRefById.get(input.activeCaseId)
          : undefined,
        snapshotsByCaseRef,
      },
      trustedSnapshots,
    };

    const AGENT_RT_TTL_MS = 5 * 60 * 1000; // 5 min
    this.cache?.set(cacheKey, result, AGENT_RT_TTL_MS);
    return result;
  }

  /** Invalidate cached agent runtime bundles after form mutations. */
  private invalidateAgentRuntimeCaches(): void {
    this.cache?.del('agent-rt:');
  }

  async updateFormData(
    userId: string,
    caseId: string,
    baseApplicationRevision: number,
    values: Record<string, string | null>,
  ): Promise<ApplicationFormDataV1> {
    const existing = await this.getRecord(userId, caseId);
    if (existing.applicationRevision !== baseApplicationRevision) {
      throw new ConflictException({
        code: 'application_revision_stale',
        message: 'The application has changed. Refresh before saving.',
        currentApplicationRevision: existing.applicationRevision,
        application: this.toApplicationFormData(existing),
      });
    }
    const descriptors = this.fieldDescriptors(existing.workflow);
    let validated: Record<string, string | null>;
    try {
      validated = validateValueChanges(descriptors, values);
    } catch (error) {
      if (error instanceof ApplicationDomainError) {
        throw new BadRequestException({
          code: error.code,
          message: error.message,
          fieldId: error.fieldId,
        });
      }
      throw error;
    }
    const currentValues = this.valuesFromWorkflow(existing.workflow);
    const changedValues = Object.fromEntries(
      Object.entries(validated).filter(
        ([fieldId, value]) => currentValues[fieldId] !== value,
      ),
    );
    if (!Object.keys(changedValues).length) {
      return this.toApplicationFormData(existing);
    }
    const nextRevision = baseApplicationRevision + 1;
    const workflow = this.workflowWithValues(existing.workflow, changedValues);
    const fieldRevisions = {
      ...existing.fieldRevisions,
      ...Object.fromEntries(
        Object.keys(changedValues).map((fieldId) => [fieldId, nextRevision]),
      ),
    };
    const saved = await this.repository.saveFormDataRevision(
      userId,
      caseId,
      baseApplicationRevision,
      nextRevision,
      workflow,
      fieldRevisions,
    );
    if (!saved) {
      const current = await this.getRecord(userId, caseId);
      throw new ConflictException({
        code: 'application_revision_stale',
        message: 'The application has changed. Refresh before saving.',
        currentApplicationRevision: current.applicationRevision,
        application: this.toApplicationFormData(current),
      });
    }
    this.invalidateAgentRuntimeCaches();
    return this.toApplicationFormData(saved);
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
    const previousWorkflow = existing.workflow;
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
    if (input.workflow !== undefined) {
      existing.applicationRevision += 1;
      existing.workflowVersion = existing.applicationVersion;
      existing.fieldRevisions = this.reconcileFieldRevisions(
        previousWorkflow,
        workflow,
        existing.fieldRevisions,
        existing.applicationRevision,
      );
      if (workflow) {
        workflow.version = existing.applicationVersion;
      }
    }
    if (input.status === 'archived') existing.archivedAt = new Date();
    if (input.status === 'active') existing.archivedAt = null;

    const saved = await this.repository.save(existing);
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
    this.invalidateAgentRuntimeCaches();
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
    const {
      proposals: _proposals,
      applicationRevision: _applicationRevision,
      applicationVersion: _applicationVersion,
      ...workflow
    } = value;
    return this.workflowWithCanonicalFieldStatuses({
      ...workflow,
      ...(typeof workflow.templateId === 'string'
        ? { templateId: canonicalTemplateId(workflow.templateId) }
        : {}),
      id: caseId,
      updatedAt: new Date().toISOString(),
    });
  }

  private workflowWithCanonicalFieldStatuses(
    workflow: Record<string, unknown>,
  ): Record<string, unknown> {
    if (!Array.isArray(workflow.fields)) return workflow;
    return {
      ...workflow,
      fields: workflow.fields.map((rawField) => {
        if (
          !rawField ||
          typeof rawField !== 'object' ||
          Array.isArray(rawField)
        ) {
          return rawField;
        }
        const field = rawField as Record<string, unknown>;
        const hasValue =
          typeof field.value === 'string' && Boolean(field.value.trim());
        return {
          ...field,
          status:
            hasValue && field.status === 'conflict'
              ? 'conflict'
              : hasValue
                ? 'confirmed'
                : 'missing',
        };
      }),
    };
  }

  private workflowWithValues(
    workflow: Record<string, unknown> | null,
    values: Record<string, string | null>,
  ): Record<string, unknown> {
    if (!workflow || !Array.isArray(workflow.fields)) {
      throw new BadRequestException({
        code: 'application_form_unavailable',
        message: 'This application does not have editable form data.',
      });
    }
    const now = new Date().toISOString();
    return {
      ...workflow,
      updatedAt: now,
      fields: workflow.fields.map((field) => {
        if (!field || typeof field !== 'object' || Array.isArray(field)) {
          return field;
        }
        const current = field as Record<string, unknown>;
        const fieldId = typeof current.id === 'string' ? current.id : '';
        if (!(fieldId in values)) return current;
        const value = values[fieldId] ?? null;
        return {
          ...current,
          value: value ?? '',
          status: value ? 'confirmed' : 'missing',
          source: 'user',
          updatedAt: now,
        };
      }),
    };
  }

  private toApplicationFormData(record: VisaCaseRecord): ApplicationFormDataV1 {
    const workflow = record.workflow;
    if (
      !workflow ||
      typeof workflow.templateId !== 'string' ||
      !Number.isInteger(Number(workflow.templateVersion)) ||
      !Array.isArray(workflow.fields)
    ) {
      throw new BadRequestException({
        code: 'application_form_unavailable',
        message: 'This application does not have a supported form schema.',
      });
    }
    const values = workflow.fields.reduce<Record<string, string | null>>(
      (result, field) => {
        if (!field || typeof field !== 'object' || Array.isArray(field)) {
          return result;
        }
        const value = field as Record<string, unknown>;
        if (typeof value.id !== 'string') return result;
        result[value.id] =
          typeof value.value === 'string'
            ? value.value
            : value.value == null
              ? null
              : JSON.stringify(value.value);
        return result;
      },
      {},
    );
    return {
      schemaVersion: 1,
      templateId: workflow.templateId,
      templateVersion: Number(workflow.templateVersion),
      applicationRevision: record.applicationRevision,
      applicationVersion: record.applicationVersion,
      values,
    };
  }

  private valuesFromWorkflow(
    workflow: Record<string, unknown> | null,
  ): Record<string, string | null> {
    if (!workflow || !Array.isArray(workflow.fields)) return {};
    return workflow.fields.reduce<Record<string, string | null>>(
      (result, rawField) => {
        if (
          !rawField ||
          typeof rawField !== 'object' ||
          Array.isArray(rawField)
        ) {
          return result;
        }
        const field = rawField as Record<string, unknown>;
        if (typeof field.id !== 'string') return result;
        result[field.id] =
          typeof field.value === 'string'
            ? field.value
            : field.value == null
              ? null
              : JSON.stringify(field.value);
        return result;
      },
      {},
    );
  }

  private fieldDescriptors(
    workflow: Record<string, unknown> | null,
  ): ApplicationFieldDescriptor[] {
    if (
      !workflow ||
      typeof workflow.templateId !== 'string' ||
      !Number.isInteger(Number(workflow.templateVersion)) ||
      !resolveTemplateIdentity(
        canonicalTemplateId(workflow.templateId),
        Number(workflow.templateVersion),
      ) ||
      !Array.isArray(workflow.fields)
    ) {
      throw new BadRequestException({
        code: 'application_template_unsupported',
        message: 'This application template version is read-only.',
      });
    }
    return workflow.fields
      .filter(
        (field): field is Record<string, unknown> =>
          Boolean(field) && typeof field === 'object' && !Array.isArray(field),
      )
      .filter((field) => typeof field.id === 'string')
      .map((field) => {
        const dataType = this.normalizeFieldType(field.type);
        return {
          id: String(field.id),
          section:
            typeof field.section === 'string' ? field.section : 'Application',
          label:
            typeof field.label === 'string' ? field.label : String(field.id),
          dataType,
          required: Boolean(field.required),
          visible: field.visible !== false,
          options: Array.isArray(field.options)
            ? field.options.filter(
                (value): value is string => typeof value === 'string',
              )
            : defaultFieldOptions(String(field.id), dataType),
          minLength:
            typeof field.minLength === 'number' ? field.minLength : undefined,
          maxLength:
            typeof field.maxLength === 'number' ? field.maxLength : 4000,
        };
      });
  }

  private fieldDescriptorsForRead(
    workflow: Record<string, unknown>,
  ): ApplicationFieldDescriptor[] {
    if (!Array.isArray(workflow.fields)) return [];
    return workflow.fields
      .filter(
        (field): field is Record<string, unknown> =>
          Boolean(field) && typeof field === 'object' && !Array.isArray(field),
      )
      .filter((field) => typeof field.id === 'string')
      .map((field) => {
        const dataType = this.normalizeFieldType(field.type);
        return {
          id: String(field.id),
          section:
            typeof field.section === 'string' ? field.section : 'Application',
          label:
            typeof field.label === 'string' ? field.label : String(field.id),
          dataType,
          required: Boolean(field.required),
          visible: field.visible !== false,
          options: defaultFieldOptions(String(field.id), dataType),
          maxLength: 4000,
        };
      });
  }

  private boundedFieldsForAgent(workflow: Record<string, unknown>) {
    const descriptors = this.fieldDescriptorsForRead(workflow);
    const values = this.valuesFromWorkflow(workflow);
    const fields: ApplicationFieldDescriptor[] = [];
    const boundedValues: Record<string, string | null> = {};
    let characters = 0;
    for (const descriptor of descriptors) {
      if (fields.length >= 80) break;
      const value = values[descriptor.id] ?? null;
      const size = JSON.stringify({ descriptor, value }).length;
      if (characters + size > 32_000) break;
      characters += size;
      fields.push(descriptor);
      boundedValues[descriptor.id] = value;
    }
    return {
      fields,
      values: boundedValues,
      truncated: fields.length < descriptors.length,
    };
  }

  private normalizeFieldType(
    value: unknown,
  ): ApplicationFieldDescriptor['dataType'] {
    return value === 'date' ||
      value === 'country' ||
      value === 'boolean' ||
      value === 'textarea'
      ? value
      : 'text';
  }

  private initialFieldRevisions(
    workflow: Record<string, unknown> | null,
    revision: number,
  ): Record<string, number> {
    if (!workflow || !Array.isArray(workflow.fields)) return {};
    return Object.fromEntries(
      workflow.fields
        .filter(
          (field): field is Record<string, unknown> =>
            Boolean(field) &&
            typeof field === 'object' &&
            !Array.isArray(field),
        )
        .map((field) => field.id)
        .filter((id): id is string => typeof id === 'string')
        .map((id) => [id, revision]),
    );
  }

  private reconcileFieldRevisions(
    previousWorkflow: Record<string, unknown> | null,
    nextWorkflow: Record<string, unknown> | null,
    currentRevisions: Record<string, number>,
    nextRevision: number,
  ): Record<string, number> {
    const previousValues = this.workflowFieldValues(previousWorkflow);
    const nextValues = this.workflowFieldValues(nextWorkflow);
    return Object.fromEntries(
      Object.entries(nextValues).map(([fieldId, value]) => [
        fieldId,
        Object.hasOwn(previousValues, fieldId) &&
        Object.is(previousValues[fieldId], value)
          ? (currentRevisions[fieldId] ?? nextRevision)
          : nextRevision,
      ]),
    );
  }

  private workflowFieldValues(
    workflow: Record<string, unknown> | null,
  ): Record<string, unknown> {
    if (!workflow || !Array.isArray(workflow.fields)) return {};
    return Object.fromEntries(
      workflow.fields.flatMap((field) => {
        if (
          !field ||
          typeof field !== 'object' ||
          Array.isArray(field) ||
          typeof (field as Record<string, unknown>).id !== 'string'
        ) {
          return [];
        }
        const record = field as Record<string, unknown>;
        return [[record.id as string, record.value ?? null]];
      }),
    );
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
      ...(input.dependants !== undefined
        ? { dependants: input.dependants }
        : {}),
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
      workflow: record.workflow
        ? this.workflowWithCanonicalFieldStatuses(record.workflow)
        : undefined,
      workflowVersion: record.workflowVersion,
      applicationRevision: record.applicationRevision,
      applicationVersion: record.applicationVersion,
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

  async saveFormDataRevision(
    userId: string,
    caseId: string,
    baseApplicationRevision: number,
    nextApplicationRevision: number,
    workflow: Record<string, unknown>,
    fieldRevisions: Record<string, number>,
  ) {
    const record = this.records.get(caseId);
    if (
      !record ||
      record.userId !== userId ||
      record.applicationRevision !== baseApplicationRevision
    ) {
      return null;
    }
    record.workflow = workflow;
    record.applicationRevision = nextApplicationRevision;
    record.fieldRevisions = fieldRevisions;
    return this.save(record);
  }
}
