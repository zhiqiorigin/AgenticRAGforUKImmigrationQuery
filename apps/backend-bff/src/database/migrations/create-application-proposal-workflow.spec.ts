import type { QueryRunner } from 'typeorm';
import { CreateApplicationProposalWorkflow1785594000000 } from './1785594000000-CreateApplicationProposalWorkflow';

describe('CreateApplicationProposalWorkflow migration', () => {
  it('backfills the revision layers before creating the proposal workflow', async () => {
    const query = jest.fn().mockResolvedValue(undefined);
    const migration = new CreateApplicationProposalWorkflow1785594000000();

    await migration.up({ query } as unknown as QueryRunner);

    const sql = query.mock.calls
      .map(([statement]) => String(statement))
      .join('\n');
    expect(sql).toContain('"application_revision"');
    expect(sql).toContain('"application_version"');
    expect(sql).toContain('"field_revisions"');
    expect(sql).toContain('application_proposal_changes');
    expect(sql).toContain('application_action_receipts');
    expect(sql).toContain('application_proposal_apply_results');
    expect(sql).toContain('application_audit_outbox');
  });

  it('defines a rollback for every Round 1 persistence surface', async () => {
    const query = jest.fn().mockResolvedValue(undefined);
    const migration = new CreateApplicationProposalWorkflow1785594000000();

    await migration.down({ query } as unknown as QueryRunner);

    const sql = query.mock.calls
      .map(([statement]) => String(statement))
      .join('\n');
    expect(sql).toContain('DROP TABLE IF EXISTS "application_proposals"');
    expect(sql).toContain('DROP COLUMN IF EXISTS "application_revision"');
    expect(sql).toContain('DROP COLUMN IF EXISTS "application_action"');
  });
});
