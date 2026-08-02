import type { MigrationInterface, QueryRunner } from 'typeorm';

export class CreateApplicationProposalWorkflow1785594000000
  implements MigrationInterface
{
  name = 'CreateApplicationProposalWorkflow1785594000000';

  async up(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query(`
      ALTER TABLE "visa_cases"
      ADD COLUMN IF NOT EXISTS "application_revision" integer,
      ADD COLUMN IF NOT EXISTS "application_version" integer,
      ADD COLUMN IF NOT EXISTS "field_revisions" jsonb
    `);
    await queryRunner.query(`
      UPDATE "visa_cases"
      SET
        "application_revision" = COALESCE("application_revision", "workflow_version", 1),
        "application_version" = COALESCE(
          "application_version",
          (
            SELECT MAX(v."version")
            FROM "application_workflow_versions" v
            WHERE v."case_id" = "visa_cases"."id"
          ),
          1
        )
    `);
    await queryRunner.query(`
      UPDATE "visa_cases" c
      SET "field_revisions" = COALESCE(
        c."field_revisions",
        (
          SELECT jsonb_object_agg(field->>'id', c."application_revision")
          FROM jsonb_array_elements(COALESCE(c."workflow"->'fields', '[]'::jsonb)) field
          WHERE field ? 'id'
        ),
        '{}'::jsonb
      )
    `);
    await queryRunner.query(`
      ALTER TABLE "visa_cases"
      ALTER COLUMN "application_revision" SET DEFAULT 1,
      ALTER COLUMN "application_revision" SET NOT NULL,
      ALTER COLUMN "application_version" SET DEFAULT 1,
      ALTER COLUMN "application_version" SET NOT NULL,
      ALTER COLUMN "field_revisions" SET DEFAULT '{}'::jsonb,
      ALTER COLUMN "field_revisions" SET NOT NULL
    `);

    await queryRunner.query(`
      CREATE TABLE "application_proposals" (
        "id" uuid NOT NULL,
        "user_id" varchar(120) NOT NULL,
        "case_id" uuid NOT NULL,
        "conversation_id" uuid,
        "source_message_id" varchar(128) NOT NULL,
        "run_id" varchar(128) NOT NULL,
        "status" varchar(30) NOT NULL,
        "base_application_revision" integer NOT NULL,
        "template_id" varchar(120) NOT NULL,
        "template_version" integer NOT NULL,
        "source_label" varchar(120) NOT NULL,
        "expires_at" timestamptz NOT NULL,
        "applied_at" timestamptz,
        "created_at" timestamptz NOT NULL DEFAULT now(),
        "updated_at" timestamptz NOT NULL DEFAULT now(),
        CONSTRAINT "pk_application_proposals" PRIMARY KEY ("id"),
        CONSTRAINT "fk_application_proposals_case"
          FOREIGN KEY ("case_id") REFERENCES "visa_cases"("id") ON DELETE CASCADE,
        CONSTRAINT "fk_application_proposals_conversation"
          FOREIGN KEY ("conversation_id") REFERENCES "bff_conversations"("id") ON DELETE SET NULL,
        CONSTRAINT "uq_application_proposals_run_message"
          UNIQUE ("run_id", "source_message_id")
      )
    `);
    await queryRunner.query(`
      CREATE INDEX "idx_application_proposals_owner_case_created"
      ON "application_proposals" ("user_id", "case_id", "created_at")
    `);
    await queryRunner.query(`
      CREATE TABLE "application_proposal_changes" (
        "id" uuid NOT NULL,
        "proposal_id" uuid NOT NULL,
        "field_id" varchar(120) NOT NULL,
        "field_label" varchar(240) NOT NULL,
        "base_field_revision" integer NOT NULL,
        "current_value" text,
        "proposed_value" text,
        "edited_value" text,
        "reason" text NOT NULL,
        "severity" varchar(30) NOT NULL,
        "decision" varchar(20) NOT NULL DEFAULT 'pending',
        "citations" jsonb NOT NULL DEFAULT '[]'::jsonb,
        "created_at" timestamptz NOT NULL DEFAULT now(),
        "updated_at" timestamptz NOT NULL DEFAULT now(),
        CONSTRAINT "pk_application_proposal_changes" PRIMARY KEY ("id"),
        CONSTRAINT "fk_application_proposal_changes_proposal"
          FOREIGN KEY ("proposal_id") REFERENCES "application_proposals"("id") ON DELETE CASCADE,
        CONSTRAINT "uq_application_proposal_changes_field"
          UNIQUE ("proposal_id", "field_id")
      )
    `);
    await queryRunner.query(`
      CREATE TABLE "application_action_receipts" (
        "id" uuid NOT NULL,
        "user_id" varchar(120) NOT NULL,
        "case_id" uuid NOT NULL,
        "proposal_id" uuid NOT NULL,
        "conversation_id" uuid,
        "type" varchar(30) NOT NULL,
        "application_title" varchar(120) NOT NULL,
        "affected_field_count" integer NOT NULL,
        "affected_field_ids" jsonb NOT NULL,
        "application_revision" integer NOT NULL,
        "application_version" integer NOT NULL,
        "created_at" timestamptz NOT NULL DEFAULT now(),
        CONSTRAINT "pk_application_action_receipts" PRIMARY KEY ("id"),
        CONSTRAINT "fk_application_action_receipts_case"
          FOREIGN KEY ("case_id") REFERENCES "visa_cases"("id") ON DELETE CASCADE,
        CONSTRAINT "fk_application_action_receipts_proposal"
          FOREIGN KEY ("proposal_id") REFERENCES "application_proposals"("id") ON DELETE CASCADE,
        CONSTRAINT "fk_application_action_receipts_conversation"
          FOREIGN KEY ("conversation_id") REFERENCES "bff_conversations"("id") ON DELETE SET NULL
      )
    `);
    await queryRunner.query(`
      CREATE INDEX "idx_application_action_receipts_conversation_created"
      ON "application_action_receipts" ("conversation_id", "created_at")
    `);
    await queryRunner.query(`
      CREATE TABLE "application_proposal_apply_results" (
        "id" uuid NOT NULL,
        "user_id" varchar(120) NOT NULL,
        "proposal_id" uuid NOT NULL,
        "idempotency_key" varchar(128) NOT NULL,
        "response" jsonb NOT NULL,
        "created_at" timestamptz NOT NULL DEFAULT now(),
        CONSTRAINT "pk_application_proposal_apply_results" PRIMARY KEY ("id"),
        CONSTRAINT "fk_application_proposal_apply_results_proposal"
          FOREIGN KEY ("proposal_id") REFERENCES "application_proposals"("id") ON DELETE CASCADE,
        CONSTRAINT "uq_application_proposal_apply_idempotency"
          UNIQUE ("user_id", "proposal_id", "idempotency_key")
      )
    `);
    await queryRunner.query(`
      CREATE TABLE "application_audit_outbox" (
        "id" uuid NOT NULL,
        "event_type" varchar(80) NOT NULL,
        "payload" jsonb NOT NULL,
        "created_at" timestamptz NOT NULL DEFAULT now(),
        "published_at" timestamptz,
        CONSTRAINT "pk_application_audit_outbox" PRIMARY KEY ("id")
      )
    `);
    await queryRunner.query(`
      CREATE INDEX "idx_application_audit_outbox_pending"
      ON "application_audit_outbox" ("published_at", "created_at")
    `);
    await queryRunner.query(`
      ALTER TABLE "bff_conversation_messages"
      ADD COLUMN IF NOT EXISTS "kind" varchar(30) NOT NULL DEFAULT 'chat',
      ADD COLUMN IF NOT EXISTS "application_action_receipt_id" uuid,
      ADD COLUMN IF NOT EXISTS "application_action" jsonb
    `);
    await queryRunner.query(`
      ALTER TABLE "bff_conversation_messages"
      ADD CONSTRAINT "fk_bff_conversation_messages_application_receipt"
      FOREIGN KEY ("application_action_receipt_id")
      REFERENCES "application_action_receipts"("id") ON DELETE SET NULL
    `);
  }

  async down(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query(`
      ALTER TABLE "bff_conversation_messages"
      DROP CONSTRAINT IF EXISTS "fk_bff_conversation_messages_application_receipt",
      DROP COLUMN IF EXISTS "application_action_receipt_id",
      DROP COLUMN IF EXISTS "application_action",
      DROP COLUMN IF EXISTS "kind"
    `);
    await queryRunner.query('DROP TABLE IF EXISTS "application_audit_outbox"');
    await queryRunner.query(
      'DROP TABLE IF EXISTS "application_proposal_apply_results"',
    );
    await queryRunner.query(
      'DROP TABLE IF EXISTS "application_action_receipts"',
    );
    await queryRunner.query(
      'DROP TABLE IF EXISTS "application_proposal_changes"',
    );
    await queryRunner.query('DROP TABLE IF EXISTS "application_proposals"');
    await queryRunner.query(`
      ALTER TABLE "visa_cases"
      DROP COLUMN IF EXISTS "field_revisions",
      DROP COLUMN IF EXISTS "application_version",
      DROP COLUMN IF EXISTS "application_revision"
    `);
  }
}
