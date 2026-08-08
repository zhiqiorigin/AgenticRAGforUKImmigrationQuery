import type { MigrationInterface, QueryRunner } from 'typeorm';

export class CreateChatImageRecords1785900000000 implements MigrationInterface {
  name = 'CreateChatImageRecords1785900000000';

  async up(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query(`
      CREATE TABLE "chat_image_records" (
        "id" uuid PRIMARY KEY,
        "user_id" varchar(120) NOT NULL,
        "original_name" varchar(180) NOT NULL,
        "stored_name" varchar(500) NOT NULL,
        "mime_type" varchar(100) NOT NULL,
        "size" bigint NOT NULL,
        "width" int,
        "height" int,
        "sha256" char(64) NOT NULL,
        "created_at" timestamptz NOT NULL DEFAULT now()
      )
    `);
    await queryRunner.query(`
      CREATE INDEX "idx_chat_image_records_user"
      ON "chat_image_records" ("user_id")
    `);
  }

  async down(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query(
      `DROP INDEX IF EXISTS "idx_chat_image_records_user"`,
    );
    await queryRunner.query(`DROP TABLE IF EXISTS "chat_image_records"`);
  }
}
