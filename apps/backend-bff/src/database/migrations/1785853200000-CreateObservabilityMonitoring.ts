import type { MigrationInterface, QueryRunner } from 'typeorm';

export class CreateObservabilityMonitoring1785853200000
  implements MigrationInterface
{
  name = 'CreateObservabilityMonitoring1785853200000';

  async up(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query(`
      CREATE TABLE "bff_agent_runs" (
        "run_id" varchar(128) PRIMARY KEY, "request_id" varchar(128), "user_id" varchar(120),
        "conversation_id" uuid, "status" varchar(40) NOT NULL, "handler" varchar(80), "route" varchar(80),
        "duration_ms" integer, "input_tokens" bigint NOT NULL DEFAULT 0, "output_tokens" bigint NOT NULL DEFAULT 0,
        "total_tokens" bigint NOT NULL DEFAULT 0, "estimated_cost_micros" bigint NOT NULL DEFAULT 0,
        "usage_verified" boolean NOT NULL DEFAULT false, "error_code" varchar(80),
        "started_at" timestamptz NOT NULL, "completed_at" timestamptz,
        "created_at" timestamptz NOT NULL DEFAULT now(), "updated_at" timestamptz NOT NULL DEFAULT now()
      );
      CREATE INDEX "idx_bff_agent_runs_started_status" ON "bff_agent_runs" ("started_at", "status");
      CREATE TABLE "bff_llm_usage_records" (
        "id" uuid PRIMARY KEY, "run_id" varchar(128) NOT NULL, "call_id" varchar(128) NOT NULL,
        "provider" varchar(40) NOT NULL, "model" varchar(120) NOT NULL, "operation" varchar(80) NOT NULL,
        "input_tokens" bigint NOT NULL DEFAULT 0, "output_tokens" bigint NOT NULL DEFAULT 0,
        "total_tokens" bigint NOT NULL DEFAULT 0, "cached_input_tokens" bigint NOT NULL DEFAULT 0,
        "reasoning_tokens" bigint NOT NULL DEFAULT 0, "duration_ms" integer NOT NULL DEFAULT 0,
        "status" varchar(30) NOT NULL DEFAULT 'completed', "retry_index" integer NOT NULL DEFAULT 0,
        "estimated_cost_micros" bigint NOT NULL DEFAULT 0, "created_at" timestamptz NOT NULL DEFAULT now(),
        CONSTRAINT "uq_bff_llm_usage_run_call" UNIQUE ("run_id", "call_id")
      );
      CREATE TABLE "bff_product_events" (
        "event_id" varchar(64) PRIMARY KEY, "schema_version" varchar(30) NOT NULL, "name" varchar(80) NOT NULL,
        "user_id" varchar(120), "session_id" varchar(80) NOT NULL, "request_id" varchar(128), "run_id" varchar(128),
        "dimensions" jsonb NOT NULL DEFAULT '{}'::jsonb, "occurred_at" timestamptz NOT NULL,
        "received_at" timestamptz NOT NULL DEFAULT now()
      );
      CREATE INDEX "idx_bff_product_events_name_time" ON "bff_product_events" ("name", "occurred_at");
      CREATE TABLE "bff_durable_audit_logs" (
        "id" uuid PRIMARY KEY, "user_id" varchar(120), "action" varchar(120) NOT NULL,
        "resource_type" varchar(80), "resource_id" varchar(128), "result" varchar(20) NOT NULL,
        "metadata" jsonb, "created_at" timestamptz NOT NULL DEFAULT now()
      );
      CREATE INDEX "idx_bff_durable_audit_time_action" ON "bff_durable_audit_logs" ("created_at", "action");
    `);
  }

  async down(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query(
      `DROP TABLE IF EXISTS "bff_durable_audit_logs"; DROP TABLE IF EXISTS "bff_product_events"; DROP TABLE IF EXISTS "bff_llm_usage_records"; DROP TABLE IF EXISTS "bff_agent_runs";`,
    );
  }
}
