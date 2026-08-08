import { Injectable } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import {
  ApplicationExportRecord,
  ApplicationExportRecordEntity,
} from './entities/application-export.entity';
import {
  ApplicationMaterialFile,
  ApplicationMaterialFileRecord,
} from './entities/application-material-file.entity';

export interface ApplicationArtifactsPersistence {
  listFiles(
    userId: string,
    caseId: string,
    materialId?: string,
  ): Promise<ApplicationMaterialFile[]>;
  findFile(
    userId: string,
    caseId: string,
    materialId: string,
    fileId: string,
  ): Promise<ApplicationMaterialFile | null>;
  saveFiles(files: ApplicationMaterialFile[]): Promise<void>;
  deleteFile(fileId: string): Promise<unknown>;
  listExports(
    userId: string,
    caseId: string,
  ): Promise<ApplicationExportRecord[]>;
  findExport(
    userId: string,
    caseId: string,
    exportId: string,
  ): Promise<ApplicationExportRecord | null>;
  saveExport(record: ApplicationExportRecord): Promise<void>;
  listStoredNames(userId: string, caseId: string): Promise<string[]>;
}

@Injectable()
export class ApplicationArtifactsRepository
  implements ApplicationArtifactsPersistence
{
  constructor(
    @InjectRepository(ApplicationMaterialFileRecord)
    private readonly files: Repository<ApplicationMaterialFileRecord>,
    @InjectRepository(ApplicationExportRecordEntity)
    private readonly exports: Repository<ApplicationExportRecordEntity>,
  ) {}

  async listFiles(userId: string, caseId: string, materialId?: string) {
    const rows = await this.files.find({
      where: {
        userId,
        caseId,
        ...(materialId ? { materialId } : {}),
      },
      order: { createdAt: 'DESC' },
    });
    return rows.map((row) => this.fileFromRow(row));
  }

  async findFile(
    userId: string,
    caseId: string,
    materialId: string,
    fileId: string,
  ) {
    const row = await this.files.findOne({
      where: { id: fileId, userId, caseId, materialId },
    });
    return row ? this.fileFromRow(row) : null;
  }

  async saveFiles(files: ApplicationMaterialFile[]) {
    await this.files.save(
      files.map((file) =>
        this.files.create({
          ...file,
          size: String(file.size),
          createdAt: new Date(file.createdAt),
          updatedAt: new Date(file.updatedAt),
        }),
      ),
    );
  }

  deleteFile(fileId: string) {
    return this.files.delete(fileId);
  }

  async importFiles(files: ApplicationMaterialFile[]) {
    for (const file of files) {
      if (await this.files.exists({ where: { id: file.id } })) continue;
      await this.saveFiles([file]);
    }
  }

  async listExports(userId: string, caseId: string) {
    const rows = await this.exports.find({
      where: { userId, caseId },
      order: { createdAt: 'DESC' },
    });
    return rows.map((row) => this.exportFromRow(row));
  }

  async findExport(userId: string, caseId: string, exportId: string) {
    const row = await this.exports.findOne({
      where: { id: exportId, userId, caseId, status: 'ready' },
    });
    return row ? this.exportFromRow(row) : null;
  }

  async saveExport(record: ApplicationExportRecord) {
    await this.exports.save(
      this.exports.create({
        ...record,
        size: String(record.size),
        createdAt: new Date(record.createdAt),
        expiresAt: new Date(record.expiresAt),
      }),
    );
  }

  async importExports(records: ApplicationExportRecord[]) {
    for (const record of records) {
      if (await this.exports.exists({ where: { id: record.id } })) continue;
      await this.saveExport(record);
    }
  }

  async listStoredNames(userId: string, caseId: string) {
    const [files, exports] = await Promise.all([
      this.files.find({ where: { userId, caseId } }),
      this.exports.find({ where: { userId, caseId } }),
    ]);
    return [...files, ...exports].map((row) => row.storedName);
  }

  private fileFromRow(
    row: ApplicationMaterialFileRecord,
  ): ApplicationMaterialFile {
    return {
      ...row,
      size: Number(row.size),
      createdAt: row.createdAt.toISOString(),
      updatedAt: row.updatedAt.toISOString(),
    };
  }

  private exportFromRow(
    row: ApplicationExportRecordEntity,
  ): ApplicationExportRecord {
    return {
      ...row,
      size: Number(row.size),
      createdAt: row.createdAt.toISOString(),
      expiresAt: row.expiresAt.toISOString(),
    };
  }
}
