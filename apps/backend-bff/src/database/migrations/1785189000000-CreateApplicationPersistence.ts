import type { MigrationInterface, QueryRunner } from 'typeorm';

export class CreateApplicationPersistence1785189000000
  implements MigrationInterface
{
  name = 'CreateApplicationPersistence1785189000000';

  async up(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query(`
      CREATE TABLE "visa_cases" (
        "id" uuid NOT NULL,
        "user_id" varchar(120) NOT NULL,
        "title" varchar(120) NOT NULL,
        "status" varchar(20) NOT NULL DEFAULT 'active',
        "route" varchar(80),
        "nationality" varchar(80),
        "location" varchar(80),
        "stage" varchar(80),
        "dependants" integer,
        "known_facts" jsonb NOT NULL DEFAULT '{}'::jsonb,
        "missing_facts" jsonb NOT NULL DEFAULT '[]'::jsonb,
        "workflow" jsonb,
        "workflow_version" integer NOT NULL DEFAULT 1,
        "created_at" timestamptz NOT NULL DEFAULT now(),
        "updated_at" timestamptz NOT NULL DEFAULT now(),
        "archived_at" timestamptz,
        CONSTRAINT "pk_visa_cases" PRIMARY KEY ("id")
      )
    `);
    await queryRunner.query(`
      CREATE INDEX "idx_visa_cases_user_status_updated"
      ON "visa_cases" ("user_id", "status", "updated_at")
    `);
    await queryRunner.query(`
      CREATE TABLE "application_workflow_versions" (
        "id" uuid NOT NULL,
        "case_id" uuid NOT NULL,
        "user_id" varchar(120) NOT NULL,
        "version" integer NOT NULL,
        "snapshot" jsonb NOT NULL,
        "summary" varchar(255),
        "source" varchar(40),
        "created_at" timestamptz NOT NULL DEFAULT now(),
        CONSTRAINT "pk_application_workflow_versions" PRIMARY KEY ("id"),
        CONSTRAINT "uq_application_workflow_versions_case_version" UNIQUE ("case_id", "version"),
        CONSTRAINT "fk_application_workflow_versions_case"
          FOREIGN KEY ("case_id") REFERENCES "visa_cases"("id") ON DELETE CASCADE
      )
    `);
    await queryRunner.query(`
      CREATE TABLE "application_material_files" (
        "id" uuid NOT NULL,
        "user_id" varchar(120) NOT NULL,
        "case_id" uuid NOT NULL,
        "material_id" varchar(120) NOT NULL,
        "original_name" varchar(180) NOT NULL,
        "stored_name" varchar(500) NOT NULL,
        "mime_type" varchar(100) NOT NULL,
        "size" bigint NOT NULL,
        "sha256" char(64) NOT NULL,
        "scan_status" varchar(20) NOT NULL,
        "created_at" timestamptz NOT NULL DEFAULT now(),
        "updated_at" timestamptz NOT NULL DEFAULT now(),
        CONSTRAINT "pk_application_material_files" PRIMARY KEY ("id"),
        CONSTRAINT "fk_application_material_files_case"
          FOREIGN KEY ("case_id") REFERENCES "visa_cases"("id") ON DELETE CASCADE
      )
    `);
    await queryRunner.query(`
      CREATE INDEX "idx_application_material_files_case_material"
      ON "application_material_files" ("case_id", "material_id")
    `);
    await queryRunner.query(`
      CREATE TABLE "application_exports" (
        "id" uuid NOT NULL,
        "user_id" varchar(120) NOT NULL,
        "case_id" uuid NOT NULL,
        "workflow_version" integer NOT NULL,
        "format" varchar(10) NOT NULL,
        "status" varchar(20) NOT NULL,
        "stored_name" varchar(500) NOT NULL,
        "download_name" varchar(255) NOT NULL,
        "file_count" integer NOT NULL,
        "size" bigint NOT NULL,
        "sha256" char(64) NOT NULL,
        "created_at" timestamptz NOT NULL DEFAULT now(),
        "expires_at" timestamptz NOT NULL,
        CONSTRAINT "pk_application_exports" PRIMARY KEY ("id"),
        CONSTRAINT "fk_application_exports_case"
          FOREIGN KEY ("case_id") REFERENCES "visa_cases"("id") ON DELETE CASCADE
      )
    `);
    await queryRunner.query(`
      CREATE INDEX "idx_application_exports_case_created"
      ON "application_exports" ("case_id", "created_at")
    `);
  }

  async down(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query('DROP TABLE IF EXISTS "application_exports"');
    await queryRunner.query(
      'DROP TABLE IF EXISTS "application_material_files"',
    );
    await queryRunner.query(
      'DROP TABLE IF EXISTS "application_workflow_versions"',
    );
    await queryRunner.query('DROP TABLE IF EXISTS "visa_cases"');
  }
}
