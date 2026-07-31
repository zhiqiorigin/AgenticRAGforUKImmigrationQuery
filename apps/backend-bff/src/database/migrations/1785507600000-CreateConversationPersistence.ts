import type { MigrationInterface, QueryRunner } from 'typeorm';

export class CreateConversationPersistence1785507600000
  implements MigrationInterface
{
  name = 'CreateConversationPersistence1785507600000';

  async up(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query(`
      CREATE TABLE "bff_conversations" (
        "id" uuid NOT NULL,
        "python_conversation_id" varchar(128),
        "user_id" varchar(120),
        "case_id" uuid,
        "title" varchar(120) NOT NULL,
        "mode" varchar(20) NOT NULL DEFAULT 'agentic',
        "status" varchar(20) NOT NULL DEFAULT 'active',
        "context" jsonb NOT NULL DEFAULT '{}'::jsonb,
        "message_count" integer NOT NULL DEFAULT 0,
        "created_at" timestamptz NOT NULL DEFAULT now(),
        "updated_at" timestamptz NOT NULL DEFAULT now(),
        "archived_at" timestamptz,
        CONSTRAINT "pk_bff_conversations" PRIMARY KEY ("id"),
        CONSTRAINT "fk_bff_conversations_case"
          FOREIGN KEY ("case_id") REFERENCES "visa_cases"("id") ON DELETE SET NULL
      )
    `);
    await queryRunner.query(`
      CREATE INDEX "idx_bff_conversations_user_status_updated"
      ON "bff_conversations" ("user_id", "status", "updated_at")
    `);
    await queryRunner.query(`
      CREATE TABLE "bff_conversation_messages" (
        "id" uuid NOT NULL,
        "conversation_id" uuid NOT NULL,
        "role" varchar(20) NOT NULL,
        "text" text NOT NULL,
        "status" varchar(20) NOT NULL DEFAULT 'completed',
        "response" jsonb,
        "error" text,
        "created_at" timestamptz NOT NULL DEFAULT now(),
        "updated_at" timestamptz NOT NULL DEFAULT now(),
        CONSTRAINT "pk_bff_conversation_messages" PRIMARY KEY ("id"),
        CONSTRAINT "fk_bff_conversation_messages_conversation"
          FOREIGN KEY ("conversation_id") REFERENCES "bff_conversations"("id") ON DELETE CASCADE
      )
    `);
    await queryRunner.query(`
      CREATE INDEX "idx_bff_conversation_messages_conversation_created"
      ON "bff_conversation_messages" ("conversation_id", "created_at")
    `);
  }

  async down(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query('DROP TABLE IF EXISTS "bff_conversation_messages"');
    await queryRunner.query('DROP TABLE IF EXISTS "bff_conversations"');
  }
}
