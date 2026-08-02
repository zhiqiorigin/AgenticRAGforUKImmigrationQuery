import type { MigrationInterface, QueryRunner } from 'typeorm';

export class AddConversationImageAttachments1785766800000
  implements MigrationInterface
{
  name = 'AddConversationImageAttachments1785766800000';

  async up(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query(`
      ALTER TABLE "bff_conversation_messages"
      ADD COLUMN "attachments" jsonb
    `);
  }

  async down(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query(`
      ALTER TABLE "bff_conversation_messages"
      DROP COLUMN IF EXISTS "attachments"
    `);
  }
}
