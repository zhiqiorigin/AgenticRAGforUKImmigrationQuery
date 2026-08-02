import { ConflictException } from '@nestjs/common';
import { DataSource } from 'typeorm';
import { ApplicationProposalsService } from './application-proposals.service';
import {
  ApplicationActionReceiptRecord,
  ApplicationAuditOutboxRecord,
} from './entities/application-action-receipt.entity';
import {
  ApplicationProposalApplyResultRecord,
  ApplicationProposalChangeRecord,
  ApplicationProposalRecord,
} from './entities/application-proposal.entity';
import { ApplicationWorkflowVersionRecord } from './entities/application-workflow-version.entity';
import { VisaCaseRecord } from './entities/visa-case.entity';

describe('ApplicationProposalsService apply transaction', () => {
  function createFixture(fieldRevision = 4) {
    const proposal = Object.assign(new ApplicationProposalRecord(), {
      id: 'proposal-1',
      userId: 'user-1',
      caseId: 'case-1',
      conversationId: null,
      sourceMessageId: 'message-1',
      runId: 'run-1',
      status: 'ready_to_apply',
      baseApplicationRevision: 4,
      templateId: 'student-visa-application-flow',
      templateVersion: 3,
      sourceLabel: 'AI conversation',
      expiresAt: new Date(Date.now() + 60_000),
      appliedAt: null,
      createdAt: new Date(),
      updatedAt: new Date(),
    });
    const change = Object.assign(new ApplicationProposalChangeRecord(), {
      id: 'change-1',
      proposalId: proposal.id,
      fieldId: 'nationality',
      fieldLabel: 'Nationality',
      baseFieldRevision: 4,
      currentValue: 'China',
      proposedValue: 'France',
      editedValue: null,
      reason: 'Requested by the user',
      severity: 'normal',
      decision: 'accept',
      citations: [],
      createdAt: new Date(),
      updatedAt: new Date(),
    });
    const application = Object.assign(new VisaCaseRecord(), {
      id: 'case-1',
      userId: 'user-1',
      title: 'Student visa application',
      applicationRevision: 4,
      applicationVersion: 2,
      workflowVersion: 2,
      fieldRevisions: { nationality: fieldRevision },
      workflow: {
        templateId: 'student-visa-application-flow',
        templateVersion: 3,
        version: 2,
        fields: [
          {
            id: 'nationality',
            label: 'Nationality',
            type: 'country',
            value: 'China',
          },
        ],
      },
    });
    const applyResults: ApplicationProposalApplyResultRecord[] = [];
    const versions: ApplicationWorkflowVersionRecord[] = [];
    const receipts: ApplicationActionReceiptRecord[] = [];
    const audits: ApplicationAuditOutboxRecord[] = [];
    const manager = {
      findOne: jest.fn(async (entity, options) => {
        if (entity === ApplicationProposalApplyResultRecord) {
          return (
            applyResults.find(
              (item) =>
                item.userId === options.where.userId &&
                item.proposalId === options.where.proposalId &&
                item.idempotencyKey === options.where.idempotencyKey,
            ) ?? null
          );
        }
        if (entity === ApplicationProposalRecord) return proposal;
        if (entity === VisaCaseRecord) return application;
        return null;
      }),
      find: jest.fn(async (entity) =>
        entity === ApplicationProposalChangeRecord ? [change] : [],
      ),
      create: jest.fn((entity, input) => Object.assign(new entity(), input)),
      save: jest.fn(async (value) => {
        const now = new Date();
        value.createdAt ??= now;
        value.updatedAt ??= now;
        if (value instanceof ApplicationWorkflowVersionRecord) {
          versions.push(value);
        } else if (value instanceof ApplicationActionReceiptRecord) {
          receipts.push(value);
        } else if (value instanceof ApplicationAuditOutboxRecord) {
          audits.push(value);
        } else if (value instanceof ApplicationProposalApplyResultRecord) {
          applyResults.push(value);
        }
        return value;
      }),
      increment: jest.fn(),
    };
    const dataSource = {
      transaction: jest.fn(async (callback) => callback(manager)),
    } as unknown as DataSource;
    return {
      service: new ApplicationProposalsService(dataSource),
      application,
      proposal,
      applyResults,
      versions,
      receipts,
      audits,
    };
  }

  it('applies one accepted batch once and replays the persisted idempotent result', async () => {
    const fixture = createFixture();

    const first = await fixture.service.apply(
      'user-1',
      'proposal-1',
      'request-1',
    );
    const replay = await fixture.service.apply(
      'user-1',
      'proposal-1',
      'request-1',
    );

    expect(first).toEqual(replay);
    expect(fixture.application.applicationRevision).toBe(5);
    expect(fixture.application.applicationVersion).toBe(3);
    expect(fixture.application.fieldRevisions.nationality).toBe(5);
    expect(fixture.proposal.status).toBe('accepted');
    expect(fixture.versions).toHaveLength(1);
    expect(fixture.receipts.map((receipt) => receipt.type)).toEqual([
      'changes_applied',
    ]);
    expect(fixture.audits).toHaveLength(1);
    expect(fixture.applyResults).toHaveLength(1);
  });

  it('detects an ABA field revision conflict without writing a version or success receipt', async () => {
    const fixture = createFixture(5);

    await expect(
      fixture.service.apply('user-1', 'proposal-1', 'request-1'),
    ).rejects.toMatchObject<Partial<ConflictException>>({
      response: expect.objectContaining({ code: 'proposal_conflict' }),
    });

    expect(fixture.application.applicationRevision).toBe(4);
    expect(fixture.application.applicationVersion).toBe(2);
    expect(fixture.proposal.status).toBe('conflicted');
    expect(fixture.versions).toHaveLength(0);
    expect(fixture.applyResults).toHaveLength(0);
    expect(fixture.receipts.map((receipt) => receipt.type)).toEqual([
      'proposal_conflict',
    ]);
  });
});
