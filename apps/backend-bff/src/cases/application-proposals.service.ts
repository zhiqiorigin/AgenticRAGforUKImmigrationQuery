import {
  ApplicationDomainError,
  defaultFieldOptions,
  resolveTemplateIdentity,
  validateValueChanges,
  type ApplicationFieldDescriptor,
} from '@ukimmigrationcompass/application-domain';
import {
  BadRequestException,
  ConflictException,
  Injectable,
  NotFoundException,
} from '@nestjs/common';
import { randomUUID } from 'crypto';
import { DataSource, EntityManager } from 'typeorm';
import {
  ConversationMessageRecord,
  ConversationRecordEntity,
} from '../conversations/entities/conversation.entity';
import {
  ApplicationActionReceiptRecord,
  ApplicationAuditOutboxRecord,
} from './entities/application-action-receipt.entity';
import {
  ApplicationProposalApplyResultRecord,
  ApplicationProposalChangeRecord,
  ApplicationProposalDecision,
  ApplicationProposalRecord,
} from './entities/application-proposal.entity';
import { ApplicationWorkflowVersionRecord } from './entities/application-workflow-version.entity';
import { VisaCaseRecord } from './entities/visa-case.entity';

export interface TrustedApplicationSnapshot {
  caseRef: string;
  caseId: string;
  applicationRevision: number;
  applicationVersion: number;
  templateId: string;
  templateVersion: number;
  fieldRevisions: Record<string, number>;
  values: Record<string, string | null>;
  fields: ApplicationFieldDescriptor[];
  fieldsTruncated?: boolean;
}

export interface ApplicationProposalDraft {
  caseRef: string;
  baseApplicationRevision: number;
  templateId: string;
  templateVersion: number;
  changes: Array<{
    fieldId: string;
    currentValue: string | null;
    proposedValue: string | null;
    reason: string;
    severity: 'normal' | 'requires_confirmation' | 'conflict';
    citations?: Array<{ title: string; url: string }>;
  }>;
}

@Injectable()
export class ApplicationProposalsService {
  constructor(private readonly dataSource: DataSource) {}

  async persistAgentDraft(input: {
    userId: string;
    conversationId?: string;
    sourceMessageId: string;
    runId: string;
    draft: ApplicationProposalDraft;
    snapshots: Record<string, TrustedApplicationSnapshot>;
  }) {
    const trusted = input.snapshots[input.draft.caseRef];
    if (!trusted) {
      throw new BadRequestException({
        code: 'application_case_reference_invalid',
        message: 'The application reference is not valid for this run.',
      });
    }
    if (
      trusted.applicationRevision !== input.draft.baseApplicationRevision ||
      trusted.templateId !== input.draft.templateId ||
      trusted.templateVersion !== input.draft.templateVersion
    ) {
      throw new ConflictException({
        code: 'proposal_generation_conflict',
        message: 'The application changed before the suggestion was saved.',
      });
    }
    if (!input.draft.changes.length) return null;
    if (
      !resolveTemplateIdentity(
        input.draft.templateId,
        input.draft.templateVersion,
      )
    ) {
      throw new ConflictException({
        code: 'application_template_unsupported',
        message: 'This application template version is read-only.',
      });
    }
    if (
      new Set(input.draft.changes.map((change) => change.fieldId)).size !==
      input.draft.changes.length
    ) {
      throw new BadRequestException({
        code: 'duplicate_proposal_field',
        message: 'A proposal cannot change the same field more than once.',
      });
    }

    const proposedValues = Object.fromEntries(
      input.draft.changes.map((change) => [
        change.fieldId,
        change.proposedValue,
      ]),
    );
    try {
      validateValueChanges(trusted.fields, proposedValues);
    } catch (error) {
      this.throwDomainError(error);
    }
    for (const change of input.draft.changes) {
      if (
        !(change.fieldId in trusted.values) ||
        trusted.values[change.fieldId] !== change.currentValue
      ) {
        throw new ConflictException({
          code: 'proposal_generation_conflict',
          message: 'A target field changed before the suggestion was saved.',
          fieldId: change.fieldId,
        });
      }
    }

    return this.dataSource.transaction(async (manager) => {
      const duplicate = await manager.findOne(ApplicationProposalRecord, {
        where: {
          runId: input.runId,
          sourceMessageId: input.sourceMessageId,
        },
      });
      if (duplicate) return this.serialize(manager, duplicate);

      const currentCase = await manager.findOne(VisaCaseRecord, {
        where: { id: trusted.caseId, userId: input.userId },
        lock: { mode: 'pessimistic_read' },
      });
      if (!currentCase) throw this.notFound();
      for (const change of input.draft.changes) {
        if (
          currentCase.fieldRevisions[change.fieldId] !==
          trusted.fieldRevisions[change.fieldId]
        ) {
          throw new ConflictException({
            code: 'proposal_generation_conflict',
            message: 'A target field changed before the suggestion was saved.',
            fieldId: change.fieldId,
          });
        }
      }

      const proposal = manager.create(ApplicationProposalRecord, {
        id: randomUUID(),
        userId: input.userId,
        caseId: trusted.caseId,
        conversationId: input.conversationId ?? null,
        sourceMessageId: input.sourceMessageId,
        runId: input.runId,
        status: 'pending_review',
        baseApplicationRevision: trusted.applicationRevision,
        templateId: trusted.templateId,
        templateVersion: trusted.templateVersion,
        sourceLabel: 'AI conversation',
        expiresAt: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000),
        appliedAt: null,
      });
      await manager.save(proposal);
      await manager.save(
        ApplicationProposalChangeRecord,
        input.draft.changes.map((change) =>
          manager.create(ApplicationProposalChangeRecord, {
            id: randomUUID(),
            proposalId: proposal.id,
            fieldId: change.fieldId,
            fieldLabel:
              trusted.fields.find((field) => field.id === change.fieldId)
                ?.label ?? change.fieldId,
            baseFieldRevision: trusted.fieldRevisions[change.fieldId],
            currentValue: trusted.values[change.fieldId] ?? null,
            proposedValue: change.proposedValue,
            editedValue: null,
            reason: change.reason,
            severity: change.severity,
            decision: 'pending',
            citations: (change.citations ?? []).slice(0, 4),
          }),
        ),
      );
      return this.serialize(manager, proposal);
    });
  }

  async list(userId: string, caseId?: string) {
    const proposals = await this.dataSource.manager.find(
      ApplicationProposalRecord,
      {
        where: caseId ? { userId, caseId } : { userId },
        order: { createdAt: 'DESC' },
        take: 100,
      },
    );
    return Promise.all(
      proposals.map((proposal) =>
        this.serialize(this.dataSource.manager, proposal),
      ),
    );
  }

  async get(userId: string, proposalId: string) {
    const proposal = await this.getOwned(
      this.dataSource.manager,
      userId,
      proposalId,
    );
    return this.serialize(this.dataSource.manager, proposal);
  }

  async decide(
    userId: string,
    proposalId: string,
    changeId: string,
    decision: Exclude<ApplicationProposalDecision, 'pending'>,
    editedValue?: string | null,
  ) {
    return this.dataSource.transaction(async (manager) => {
      const proposal = await this.getOwned(manager, userId, proposalId);
      this.assertReviewable(proposal);
      const change = await manager.findOne(ApplicationProposalChangeRecord, {
        where: { id: changeId, proposalId },
      });
      if (!change) throw this.notFound();
      if (decision === 'edited') {
        if (editedValue === undefined) {
          throw new BadRequestException({
            code: 'edited_value_required',
            message: 'An edited value is required.',
          });
        }
        const application = await manager.findOneByOrFail(VisaCaseRecord, {
          id: proposal.caseId,
          userId,
        });
        const descriptors = this.descriptors(application.workflow);
        try {
          validateValueChanges(descriptors, {
            [change.fieldId]: editedValue,
          });
        } catch (error) {
          this.throwDomainError(error);
        }
        change.editedValue = editedValue;
      } else {
        change.editedValue = null;
      }
      change.decision = decision;
      await manager.save(change);
      const changes = await manager.find(ApplicationProposalChangeRecord, {
        where: { proposalId },
      });
      const remaining = changes.some((item) => item.decision === 'pending');
      const accepted = changes.some(
        (item) => item.decision === 'accept' || item.decision === 'edited',
      );
      proposal.status = remaining
        ? 'partially_reviewed'
        : accepted
          ? 'ready_to_apply'
          : 'rejected';
      await manager.save(proposal);
      return this.serialize(manager, proposal);
    });
  }

  async reject(userId: string, proposalId: string) {
    return this.dataSource.transaction(async (manager) => {
      const proposal = await this.getOwned(manager, userId, proposalId);
      this.assertReviewable(proposal);
      await manager.update(
        ApplicationProposalChangeRecord,
        { proposalId },
        { decision: 'reject', editedValue: null },
      );
      proposal.status = 'rejected';
      await manager.save(proposal);
      const application = await manager.findOneByOrFail(VisaCaseRecord, {
        id: proposal.caseId,
        userId,
      });
      await this.appendReceipt(manager, {
        proposal,
        application,
        type: 'changes_rejected',
        affectedFieldIds: [],
      });
      return this.serialize(manager, proposal);
    });
  }

  async apply(userId: string, proposalId: string, idempotencyKey: string) {
    const result = await this.dataSource.transaction(async (manager) => {
      const prior = await manager.findOne(
        ApplicationProposalApplyResultRecord,
        { where: { userId, proposalId, idempotencyKey } },
      );
      if (prior) return { response: prior.response };

      const proposal = await this.getOwned(manager, userId, proposalId, true);
      if (proposal.status === 'accepted') {
        throw new ConflictException({
          code: 'proposal_already_applied',
          message: 'This proposal has already been applied.',
        });
      }
      if (proposal.status !== 'ready_to_apply') {
        throw new ConflictException({
          code: 'proposal_not_ready',
          message: 'Review every suggested change before applying.',
        });
      }
      const application = await manager.findOne(VisaCaseRecord, {
        where: { id: proposal.caseId, userId },
        lock: { mode: 'pessimistic_write' },
      });
      if (!application) throw this.notFound();
      if (
        application.workflow == null ||
        !resolveTemplateIdentity(
          proposal.templateId,
          proposal.templateVersion,
        ) ||
        this.templateId(application.workflow) !== proposal.templateId ||
        Number(application.workflow.templateVersion) !==
          proposal.templateVersion
      ) {
        proposal.status = 'stale';
        await manager.save(proposal);
        await this.appendReceipt(manager, {
          proposal,
          application,
          type: 'proposal_stale',
          affectedFieldIds: [],
        });
        return {
          error: {
            code: 'proposal_stale',
            message:
              'The application template has changed. No changes were applied.',
          },
        };
      }
      const changes = await manager.find(ApplicationProposalChangeRecord, {
        where: { proposalId },
        order: { createdAt: 'ASC' },
      });
      const accepted = changes.filter(
        (change) =>
          change.decision === 'accept' || change.decision === 'edited',
      );
      const conflicts = accepted.filter(
        (change) =>
          application.fieldRevisions[change.fieldId] !==
          change.baseFieldRevision,
      );
      if (conflicts.length) {
        proposal.status = 'conflicted';
        await manager.save(proposal);
        await this.appendReceipt(manager, {
          proposal,
          application,
          type: 'proposal_conflict',
          affectedFieldIds: conflicts.map((change) => change.fieldId),
        });
        return {
          error: {
            code: 'proposal_conflict',
            message: 'Target fields changed. No changes were applied.',
            fieldIds: conflicts.map((change) => change.fieldId),
          },
        };
      }
      const values = Object.fromEntries(
        accepted.map((change) => [
          change.fieldId,
          change.decision === 'edited'
            ? change.editedValue
            : change.proposedValue,
        ]),
      );
      try {
        validateValueChanges(this.descriptors(application.workflow), values);
      } catch (error) {
        this.throwDomainError(error);
      }
      const nextRevision = application.applicationRevision + 1;
      const nextVersion = application.applicationVersion + 1;
      application.workflow = this.workflowWithValues(
        application.workflow,
        values,
        nextVersion,
      );
      application.applicationRevision = nextRevision;
      application.applicationVersion = nextVersion;
      application.workflowVersion = nextVersion;
      application.fieldRevisions = {
        ...application.fieldRevisions,
        ...Object.fromEntries(
          accepted.map((change) => [change.fieldId, nextRevision]),
        ),
      };
      await manager.save(application);
      await manager.save(
        manager.create(ApplicationWorkflowVersionRecord, {
          id: randomUUID(),
          userId,
          caseId: application.id,
          version: nextVersion,
          snapshot: application.workflow,
          summary: `Applied ${accepted.length} AI-suggested change${accepted.length === 1 ? '' : 's'}.`,
          source: 'ai_proposal',
        }),
      );
      proposal.status = 'accepted';
      proposal.appliedAt = new Date();
      await manager.save(proposal);
      const receipt = await this.appendReceipt(manager, {
        proposal,
        application,
        type: 'changes_applied',
        affectedFieldIds: accepted.map((change) => change.fieldId),
      });
      const response = {
        application: {
          applicationRevision: nextRevision,
          applicationVersion: nextVersion,
          formData: this.values(application.workflow),
        },
        proposal: { id: proposal.id, status: proposal.status },
        receipt: this.receiptDto(receipt),
      };
      await manager.save(
        manager.create(ApplicationProposalApplyResultRecord, {
          id: randomUUID(),
          userId,
          proposalId,
          idempotencyKey,
          response,
        }),
      );
      return { response };
    });
    if ('error' in result) {
      throw new ConflictException(result.error);
    }
    return result.response;
  }

  private async appendReceipt(
    manager: EntityManager,
    input: {
      proposal: ApplicationProposalRecord;
      application: VisaCaseRecord;
      type:
        | 'changes_applied'
        | 'changes_rejected'
        | 'proposal_conflict'
        | 'proposal_stale';
      affectedFieldIds: string[];
    },
  ) {
    const receipt = await manager.save(
      manager.create(ApplicationActionReceiptRecord, {
        id: randomUUID(),
        userId: input.proposal.userId,
        caseId: input.proposal.caseId,
        proposalId: input.proposal.id,
        conversationId: input.proposal.conversationId,
        type: input.type,
        applicationTitle: input.application.title,
        affectedFieldCount: input.affectedFieldIds.length,
        affectedFieldIds: input.affectedFieldIds,
        applicationRevision: input.application.applicationRevision,
        applicationVersion: input.application.applicationVersion,
      }),
    );
    if (input.proposal.conversationId) {
      await manager.save(
        manager.create(ConversationMessageRecord, {
          id: randomUUID(),
          conversationId: input.proposal.conversationId,
          role: 'system',
          kind: 'application_action',
          applicationActionReceiptId: receipt.id,
          applicationAction: this.receiptDto(receipt),
          text: '',
          status: 'completed',
          response: null,
          error: null,
        }),
      );
      await manager.increment(
        ConversationRecordEntity,
        { id: input.proposal.conversationId },
        'messageCount',
        1,
      );
    }
    await manager.save(
      manager.create(ApplicationAuditOutboxRecord, {
        id: randomUUID(),
        eventType: `application.${input.type}`,
        payload: {
          receiptId: receipt.id,
          proposalId: input.proposal.id,
          caseId: input.application.id,
          affectedFieldCount: input.affectedFieldIds.length,
          applicationRevision: input.application.applicationRevision,
          applicationVersion: input.application.applicationVersion,
        },
        publishedAt: null,
      }),
    );
    return receipt;
  }

  private async getOwned(
    manager: EntityManager,
    userId: string,
    proposalId: string,
    lock = false,
  ) {
    const proposal = await manager.findOne(ApplicationProposalRecord, {
      where: { id: proposalId, userId },
      ...(lock ? { lock: { mode: 'pessimistic_write' as const } } : {}),
    });
    if (!proposal) throw this.notFound();
    return proposal;
  }

  private async serialize(
    manager: EntityManager,
    proposal: ApplicationProposalRecord,
  ) {
    const changes = await manager.find(ApplicationProposalChangeRecord, {
      where: { proposalId: proposal.id },
      order: { createdAt: 'ASC' },
    });
    return {
      id: proposal.id,
      caseId: proposal.caseId,
      conversationId: proposal.conversationId,
      sourceMessageId: proposal.sourceMessageId,
      runId: proposal.runId,
      status: proposal.status,
      baseApplicationRevision: proposal.baseApplicationRevision,
      templateId: proposal.templateId,
      templateVersion: proposal.templateVersion,
      sourceLabel: proposal.sourceLabel,
      expiresAt: proposal.expiresAt.toISOString(),
      createdAt: proposal.createdAt.toISOString(),
      updatedAt: proposal.updatedAt.toISOString(),
      changes: changes.map((change) => ({
        id: change.id,
        fieldId: change.fieldId,
        fieldLabel: change.fieldLabel,
        currentValue: change.currentValue,
        proposedValue: change.proposedValue,
        editedValue: change.editedValue,
        reason: change.reason,
        severity: change.severity,
        decision: change.decision,
        citations: change.citations,
      })),
    };
  }

  private assertReviewable(proposal: ApplicationProposalRecord) {
    if (
      ['accepted', 'rejected', 'conflicted', 'stale', 'expired'].includes(
        proposal.status,
      )
    ) {
      throw new ConflictException({
        code: 'proposal_closed',
        message: 'This proposal can no longer be changed.',
      });
    }
    if (proposal.expiresAt.getTime() <= Date.now()) {
      throw new ConflictException({
        code: 'proposal_expired',
        message: 'This proposal has expired.',
      });
    }
  }

  private descriptors(
    workflow: Record<string, unknown> | null,
  ): ApplicationFieldDescriptor[] {
    if (!workflow || !Array.isArray(workflow.fields)) {
      throw new BadRequestException({
        code: 'application_form_unavailable',
        message: 'Application form data is unavailable.',
      });
    }
    return workflow.fields
      .filter(
        (field): field is Record<string, unknown> =>
          Boolean(field) && typeof field === 'object' && !Array.isArray(field),
      )
      .filter((field) => typeof field.id === 'string')
      .map((field) => {
        const dataType =
          field.type === 'date' ||
          field.type === 'country' ||
          field.type === 'boolean' ||
          field.type === 'textarea'
            ? field.type
            : 'text';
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

  private workflowWithValues(
    workflow: Record<string, unknown>,
    values: Record<string, string | null>,
    applicationVersion: number,
  ) {
    const now = new Date().toISOString();
    const fields = (workflow.fields as Array<Record<string, unknown>>).map(
      (field) =>
        typeof field.id === 'string' && field.id in values
          ? {
              ...field,
              value: values[field.id] ?? '',
              status: values[field.id] ? 'confirmed' : 'missing',
              source: 'conversation',
              updatedAt: now,
            }
          : field,
    );
    return {
      ...workflow,
      version: applicationVersion,
      fields,
      updatedAt: now,
    };
  }

  private values(workflow: Record<string, unknown>) {
    return Object.fromEntries(
      (workflow.fields as Array<Record<string, unknown>>)
        .filter((field) => typeof field.id === 'string')
        .map((field) => [
          field.id,
          typeof field.value === 'string' ? field.value : null,
        ]),
    );
  }

  private templateId(workflow: Record<string, unknown>) {
    return typeof workflow.templateId === 'string' ? workflow.templateId : '';
  }

  private receiptDto(receipt: ApplicationActionReceiptRecord) {
    return {
      id: receipt.id,
      type: receipt.type,
      proposalId: receipt.proposalId,
      caseId: receipt.caseId,
      applicationTitle: receipt.applicationTitle,
      affectedFieldCount: receipt.affectedFieldCount,
      affectedFieldIds: receipt.affectedFieldIds,
      applicationRevision: receipt.applicationRevision,
      applicationVersion: receipt.applicationVersion,
      occurredAt: receipt.createdAt.toISOString(),
    };
  }

  private throwDomainError(error: unknown): never {
    if (error instanceof ApplicationDomainError) {
      throw new BadRequestException({
        code: error.code,
        message: error.message,
        fieldId: error.fieldId,
      });
    }
    throw error;
  }

  private notFound() {
    return new NotFoundException({
      code: 'proposal_not_found',
      message: 'Proposal not found.',
    });
  }
}
