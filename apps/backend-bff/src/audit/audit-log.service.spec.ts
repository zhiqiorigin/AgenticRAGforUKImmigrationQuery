import { AuditLogService } from './audit-log.service';

describe('AuditLogService', () => {
  it('records sanitized audit metadata', () => {
    const service = new AuditLogService();

    service.record({
      userId: 'user-1',
      action: 'chat.agentic.completed',
      resourceType: 'conversation',
      resourceId: 'conversation-1',
      result: 'success',
      metadata: {
        question: 'sensitive question',
        answer: 'sensitive answer',
        citationCount: 2,
      },
    });

    expect(service.list()).toEqual([
      expect.objectContaining({
        metadata: { citationCount: 2 },
      }),
    ]);
  });
});
