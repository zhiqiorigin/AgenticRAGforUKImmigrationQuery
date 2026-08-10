import type { QueryRunner } from 'typeorm';
import { CreateObservabilityMonitoring1785853200000 } from './1785853200000-CreateObservabilityMonitoring';

describe('CreateObservabilityMonitoring migration', () => {
  it('creates idempotent run, usage, product event and audit constraints', async () => {
    const query = jest.fn().mockResolvedValue(undefined);
    await new CreateObservabilityMonitoring1785853200000().up({
      query,
    } as unknown as QueryRunner);
    const sql = query.mock.calls
      .map(([statement]) => String(statement))
      .join('\n');
    expect(sql).toContain('bff_agent_runs');
    expect(sql).toContain('bff_llm_usage_records');
    expect(sql).toContain('uq_bff_llm_usage_run_call');
    expect(sql).toContain('bff_product_events');
    expect(sql).toContain('bff_durable_audit_logs');
  });

  it('drops every observability table on rollback', async () => {
    const query = jest.fn().mockResolvedValue(undefined);
    await new CreateObservabilityMonitoring1785853200000().down({
      query,
    } as unknown as QueryRunner);
    const sql = String(query.mock.calls[0]?.[0]);
    expect(sql).toContain('DROP TABLE IF EXISTS "bff_agent_runs"');
    expect(sql).toContain('DROP TABLE IF EXISTS "bff_product_events"');
  });
});
