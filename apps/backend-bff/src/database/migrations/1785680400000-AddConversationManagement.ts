import type { MigrationInterface, QueryRunner } from 'typeorm';

export class AddConversationManagement1785680400000
  implements MigrationInterface
{
  name = 'AddConversationManagement1785680400000';

  async up(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query(`
      ALTER TABLE "bff_conversations"
      ADD COLUMN "sort_order" integer NOT NULL DEFAULT 0
    `);
    await queryRunner.query(`
      WITH ranked AS (
        SELECT id, row_number() OVER (
          PARTITION BY user_id, status
          ORDER BY updated_at DESC, id ASC
        ) AS position
        FROM "bff_conversations"
      )
      UPDATE "bff_conversations" AS conversation
      SET "sort_order" = ranked.position
      FROM ranked
      WHERE conversation.id = ranked.id
    `);
    await queryRunner.query(`
      CREATE INDEX "idx_bff_conversations_user_status_order"
      ON "bff_conversations" ("user_id", "status", "sort_order")
    `);
  }

  async down(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query(
      'DROP INDEX IF EXISTS "idx_bff_conversations_user_status_order"',
    );
    await queryRunner.query(
      'ALTER TABLE "bff_conversations" DROP COLUMN IF EXISTS "sort_order"',
    );
  }
}
