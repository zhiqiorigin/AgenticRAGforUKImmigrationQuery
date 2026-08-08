import type { QueryRunner } from 'typeorm';
import { AddConversationManagement1785680400000 } from './1785680400000-AddConversationManagement';

describe('AddConversationManagement migration', () => {
  it('adds and backfills persistent conversation ordering', async () => {
    const query = jest.fn().mockResolvedValue(undefined);
    const migration = new AddConversationManagement1785680400000();

    await migration.up({ query } as unknown as QueryRunner);

    const sql = query.mock.calls
      .map(([statement]) => String(statement))
      .join('\n');
    expect(sql).toContain('"sort_order"');
    expect(sql).toContain('row_number()');
    expect(sql).toContain('idx_bff_conversations_user_status_order');
  });

  it('removes the ordering index and column on rollback', async () => {
    const query = jest.fn().mockResolvedValue(undefined);
    const migration = new AddConversationManagement1785680400000();

    await migration.down({ query } as unknown as QueryRunner);

    const sql = query.mock.calls
      .map(([statement]) => String(statement))
      .join('\n');
    expect(sql).toContain('DROP INDEX');
    expect(sql).toContain('DROP COLUMN');
  });
});
