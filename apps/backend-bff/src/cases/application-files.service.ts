import {
  BadRequestException,
  Inject,
  Injectable,
  NotFoundException,
  PayloadTooLargeException,
  UnprocessableEntityException,
  Optional,
} from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { createHash, createHmac, randomUUID, timingSafeEqual } from 'crypto';
import { existsSync } from 'fs';
import { mkdir, readFile, rm, stat, unlink, writeFile } from 'fs/promises';
import { basename, extname, resolve, sep } from 'path';
import { Mutex } from 'async-mutex';
import JSZip from 'jszip';
import PDFDocument from 'pdfkit';
import { CasesService } from './cases.service';
import { ApplicationMalwareScannerService } from './application-malware-scanner.service';
import type {
  ApplicationExportFormat,
  ApplicationExportRecord,
} from './entities/application-export.entity';
import type { ApplicationMaterialFile } from './entities/application-material-file.entity';
import { ApplicationArtifactsRepository } from './application-artifacts.repository';
import type { ApplicationArtifactsPersistence } from './application-artifacts.repository';

type ExportField = {
  id?: string;
  section?: string;
  label?: string;
  value?: string;
  required?: boolean;
  status?: string;
};

type ExportStep = {
  id?: string;
  title?: string;
  description?: string;
  status?: string;
};

type ExportMaterial = {
  id?: string;
  title?: string;
  category?: string;
  requirement?: string;
  reason?: string;
  status?: string;
  note?: string;
  citations?: Array<{ title?: string; url?: string }>;
};

type WorkflowSnapshot = {
  id: string;
  title: string;
  route: string;
  goal?: string;
  stage?: string;
  version: number;
  templateId?: string;
  templateVersion?: number;
  updatedAt?: string;
  fields: ExportField[];
  steps: ExportStep[];
  materials: ExportMaterial[];
};

type ApplicationFormFieldSnapshot = {
  id: string;
  label: string;
  value: string;
  required: boolean;
};

type ApplicationFormSectionSnapshot = {
  id: string;
  title: string;
  fields: ApplicationFormFieldSnapshot[];
};

type ApplicationFormSnapshot = {
  title: string;
  sections: ApplicationFormSectionSnapshot[];
};

type MaterialFileUpload = {
  originalname: string;
  mimetype: string;
  size: number;
  buffer: Buffer;
};

const MAX_UPLOAD_FILES = 10;

@Injectable()
export class ApplicationFilesService {
  private readonly mutex = new Mutex();
  private readonly storageRoot: string;
  private readonly maxFileBytes: number;
  private readonly maxCaseBytes: number;
  private readonly artifacts: ApplicationArtifactsPersistence;

  constructor(
    private readonly config: ConfigService,
    private readonly casesService: CasesService,
    private readonly malwareScanner: ApplicationMalwareScannerService,
    @Optional()
    @Inject(ApplicationArtifactsRepository)
    artifacts?: ApplicationArtifactsPersistence,
  ) {
    this.storageRoot = resolve(
      this.config.get<string>('APPLICATION_STORAGE_DIR')?.trim() ||
        resolve(process.cwd(), 'data', 'application-files'),
    );
    this.maxFileBytes = this.readPositiveNumber(
      'APPLICATION_MAX_FILE_BYTES',
      15 * 1024 * 1024,
    );
    this.maxCaseBytes = this.readPositiveNumber(
      'APPLICATION_MAX_CASE_BYTES',
      100 * 1024 * 1024,
    );
    this.artifacts = artifacts ?? new InMemoryApplicationArtifactsPersistence();
  }

  async uploadFiles(
    userId: string,
    caseId: string,
    materialId: string,
    uploads: MaterialFileUpload[],
  ) {
    await this.assertOwnedCase(userId, caseId);
    this.assertSafeSegment(materialId, 'materialId');
    if (!uploads.length) {
      throw new BadRequestException({
        code: 'material_file_required',
        message: 'Select at least one material file.',
      });
    }
    if (uploads.length > MAX_UPLOAD_FILES) {
      throw new BadRequestException({
        code: 'too_many_material_files',
        message: `A maximum of ${MAX_UPLOAD_FILES} files can be uploaded at once.`,
      });
    }

    const prepared = await Promise.all(
      uploads.map(async (upload) => {
        if (!upload.buffer?.length) {
          throw new BadRequestException({
            code: 'empty_material_file',
            message: 'Empty files cannot be uploaded.',
          });
        }
        if (upload.size > this.maxFileBytes) {
          throw new PayloadTooLargeException({
            code: 'material_file_too_large',
            message: `Each file must be no larger than ${this.maxFileBytes} bytes.`,
          });
        }
        const detected = this.detectFileType(upload.buffer);
        if (!detected) {
          throw new UnprocessableEntityException({
            code: 'unsupported_material_file',
            message: 'Only PDF, JPEG, PNG, and WebP files are supported.',
          });
        }
        if (
          upload.mimetype &&
          upload.mimetype !== 'application/octet-stream' &&
          upload.mimetype !== detected.mimeType
        ) {
          throw new UnprocessableEntityException({
            code: 'material_file_type_mismatch',
            message: `The content of ${this.sanitizeOriginalName(upload.originalname)} does not match its declared file type.`,
          });
        }
        const scanStatus = await this.malwareScanner.scan(upload.buffer);
        return {
          upload,
          detected,
          scanStatus,
          originalName: this.sanitizeOriginalName(upload.originalname),
          sha256: this.sha256(upload.buffer),
        };
      }),
    );

    return this.mutex.runExclusive(async () => {
      const existingFiles = await this.artifacts.listFiles(userId, caseId);
      const existingSize = existingFiles.reduce(
        (total, file) => total + file.size,
        0,
      );
      const incomingSize = prepared.reduce(
        (total, file) => total + file.upload.size,
        0,
      );
      if (existingSize + incomingSize > this.maxCaseBytes) {
        throw new PayloadTooLargeException({
          code: 'case_material_limit_exceeded',
          message: `Application materials must not exceed ${this.maxCaseBytes} bytes in total.`,
        });
      }

      const targetDirectory = this.resolveInsideStorage(
        'files',
        caseId,
        materialId,
      );
      await mkdir(targetDirectory, { recursive: true });
      const now = new Date().toISOString();
      const created: ApplicationMaterialFile[] = [];

      try {
        for (const item of prepared) {
          const id = randomUUID();
          const storedName = [
            'files',
            caseId,
            materialId,
            `${id}${item.detected.extension}`,
          ].join('/');
          await writeFile(
            this.resolveInsideStorage(...storedName.split('/')),
            item.upload.buffer,
            { flag: 'wx' },
          );
          created.push({
            id,
            userId,
            caseId,
            materialId,
            originalName: item.originalName,
            storedName,
            mimeType: item.detected.mimeType,
            size: item.upload.size,
            sha256: item.sha256,
            scanStatus: item.scanStatus,
            createdAt: now,
            updatedAt: now,
          });
        }
        await this.artifacts.saveFiles(created);
      } catch (error) {
        await Promise.all(
          created.map((file) =>
            unlink(
              this.resolveInsideStorage(...file.storedName.split('/')),
            ).catch(() => undefined),
          ),
        );
        throw error;
      }

      return created.map((file) => this.publicMaterialFile(file));
    });
  }

  async listFiles(userId: string, caseId: string, materialId?: string) {
    await this.assertOwnedCase(userId, caseId);
    if (materialId) this.assertSafeSegment(materialId, 'materialId');
    return (await this.artifacts.listFiles(userId, caseId, materialId)).map(
      (file) => this.publicMaterialFile(file),
    );
  }

  async getMaterialDownload(
    userId: string,
    caseId: string,
    materialId: string,
    fileId: string,
  ) {
    await this.assertOwnedCase(userId, caseId);
    const file = await this.artifacts.findFile(
      userId,
      caseId,
      materialId,
      fileId,
    );
    if (!file) this.throwFileNotFound();
    const path = this.resolveInsideStorage(...file.storedName.split('/'));
    await this.assertStoredFileExists(path);
    return { file: this.publicMaterialFile(file), path };
  }

  async deleteFile(
    userId: string,
    caseId: string,
    materialId: string,
    fileId: string,
  ) {
    await this.assertOwnedCase(userId, caseId);
    return this.mutex.runExclusive(async () => {
      const file = await this.artifacts.findFile(
        userId,
        caseId,
        materialId,
        fileId,
      );
      if (!file) this.throwFileNotFound();
      await unlink(
        this.resolveInsideStorage(...file.storedName.split('/')),
      ).catch((error: NodeJS.ErrnoException) => {
        if (error.code !== 'ENOENT') throw error;
      });
      await this.artifacts.deleteFile(fileId);
      return { deleted: true, fileId };
    });
  }

  async createExport(
    userId: string,
    caseId: string,
    input: {
      format: ApplicationExportFormat;
      workflowVersion: number;
      workflow: Record<string, unknown>;
      form: Record<string, unknown>;
      includeManifest?: boolean;
    },
  ) {
    await this.assertOwnedCase(userId, caseId);
    const workflow = this.parseWorkflow(input.workflow, caseId);
    const form = this.parseForm(input.form);
    if (workflow.version !== input.workflowVersion) {
      throw new BadRequestException({
        code: 'workflow_version_mismatch',
        message: 'The requested version does not match the workflow snapshot.',
      });
    }

    return this.mutex.runExclusive(async () => {
      const materialFiles = await this.artifacts.listFiles(userId, caseId);
      const pdf = await this.buildPdf(workflow, form);
      const exportId = randomUUID();
      const createdAt = new Date();
      const expiresAt = new Date(
        createdAt.getTime() +
          this.readPositiveNumber('EXPORT_RETENTION_MS', 24 * 60 * 60 * 1000),
      );
      const extension = input.format === 'pdf' ? 'pdf' : 'zip';
      const storedName = ['exports', caseId, `${exportId}.${extension}`].join(
        '/',
      );
      const downloadName = `${this.safeArchiveName(workflow.title)}-v${workflow.version}.${extension}`;
      const bytes =
        input.format === 'pdf'
          ? pdf
          : await this.buildZip(
              workflow,
              materialFiles,
              pdf,
              input.includeManifest ?? false,
            );
      const target = this.resolveInsideStorage(...storedName.split('/'));
      await mkdir(resolve(target, '..'), { recursive: true });
      await writeFile(target, bytes, { flag: 'wx' });

      const record: ApplicationExportRecord = {
        id: exportId,
        userId,
        caseId,
        workflowVersion: workflow.version,
        format: input.format,
        status: 'ready',
        storedName,
        downloadName,
        fileCount: materialFiles.length,
        size: bytes.length,
        sha256: this.sha256(bytes),
        createdAt: createdAt.toISOString(),
        expiresAt: expiresAt.toISOString(),
      };
      await this.artifacts.saveExport(record);
      return this.publicExport(record);
    });
  }

  async listExports(userId: string, caseId: string) {
    await this.assertOwnedCase(userId, caseId);
    return (await this.artifacts.listExports(userId, caseId)).map((item) =>
      this.publicExport(item),
    );
  }

  async getExportDownload(
    userId: string,
    caseId: string,
    exportId: string,
    token: string,
  ) {
    await this.assertOwnedCase(userId, caseId);
    const record = await this.artifacts.findExport(userId, caseId, exportId);
    if (!record) {
      throw new NotFoundException({
        code: 'application_export_not_found',
        message: 'Application export not found.',
      });
    }
    this.verifyDownloadToken(record, token);
    const path = this.resolveInsideStorage(...record.storedName.split('/'));
    await this.assertStoredFileExists(path);
    return { export: this.publicExport(record), path };
  }

  private async buildPdf(
    workflow: WorkflowSnapshot,
    form: ApplicationFormSnapshot,
  ): Promise<Buffer> {
    const doc = new PDFDocument({
      size: 'A4',
      bufferPages: true,
      margins: { top: 42, right: 42, bottom: 42, left: 42 },
      info: {
        Title: `${form.title} application form`,
        Author: 'UKVisaCompass',
        Subject: 'Application form field and value snapshot',
      },
    });
    const font = this.resolveReportFont();
    if (font) doc.font(font);
    const chunks: Buffer[] = [];
    doc.on('data', (chunk: Buffer) => chunks.push(chunk));
    const complete = new Promise<Buffer>((resolveBuffer, reject) => {
      doc.on('end', () => resolveBuffer(Buffer.concat(chunks)));
      doc.on('error', reject);
    });

    doc.fillColor('#111111').fontSize(22).text(form.title);
    doc.moveDown(0.25);
    doc
      .fillColor('#444444')
      .fontSize(9)
      .text(`${workflow.title} · ${workflow.route} · V${workflow.version}`);
    doc.moveDown(0.2);
    doc
      .fillColor('#666666')
      .fontSize(8)
      .text(`生成时间：${new Date().toLocaleString('zh-CN')}`);

    for (const section of form.sections) {
      this.pdfSection(doc, section.title);
      for (const field of section.fields) {
        this.pdfFormField(doc, field);
      }
    }
    const pageRange = doc.bufferedPageRange();
    for (let pageIndex = 0; pageIndex < pageRange.count; pageIndex += 1) {
      doc.switchToPage(pageRange.start + pageIndex);
      doc.save();
      doc
        .fillColor('#111111')
        .fontSize(7)
        .text(
          `UKVisaCompass  ·  ${pageIndex + 1}/${pageRange.count}`,
          doc.page.margins.left,
          doc.page.height - doc.page.margins.bottom - 10,
          {
            width:
              doc.page.width - doc.page.margins.left - doc.page.margins.right,
            align: 'right',
            height: 9,
          },
        );
      doc.restore();
    }
    doc.end();
    return complete;
  }

  private async buildZip(
    workflow: WorkflowSnapshot,
    files: ApplicationMaterialFile[],
    pdf: Buffer,
    includeManifest: boolean,
  ) {
    const zip = new JSZip();
    zip.file('00-使用说明.txt', this.buildReadme(workflow, files));
    zip.file('01-申请表.pdf', pdf);
    zip.file('02-缺失和待确认事项.txt', this.buildMissingReport(workflow));
    zip.file('03-GOV.UK政策来源.txt', this.buildPolicySourcesReport(workflow));

    const usedNames = new Set<string>();
    for (const file of files) {
      const material = workflow.materials.find(
        (item) => item.id === file.materialId,
      );
      const title = this.safeArchiveName(
        material?.title || file.materialId || '未分类材料',
      );
      const extension = extname(file.originalName).toLowerCase();
      const renamedFile = this.uniqueArchiveName(
        `${title}${extension}`,
        usedNames,
      );
      const path = this.resolveInsideStorage(...file.storedName.split('/'));
      try {
        zip.file(`上传材料/${renamedFile}`, await readFile(path));
      } catch (error) {
        const fileError = error as NodeJS.ErrnoException;
        if (fileError.code !== 'ENOENT') throw error;
        zip.file(
          `上传材料/${title}-文件缺失-${file.id}.txt`,
          `原文件 ${file.originalName} 在存储中不存在，请重新上传后再次生成准备包。`,
        );
      }
    }

    if (includeManifest) {
      zip.file(
        '附录/原始数据备份.json',
        JSON.stringify(
          {
            exportedAt: new Date().toISOString(),
            notice: '申请准备数据，不是已经提交的 GOV.UK 申请。',
            workflow,
            files: files.map((file) => this.publicMaterialFile(file)),
          },
          null,
          2,
        ),
      );
    }
    return zip.generateAsync({
      type: 'nodebuffer',
      compression: 'DEFLATE',
      compressionOptions: { level: 6 },
    });
  }

  private buildReadme(
    workflow: WorkflowSnapshot,
    files: ApplicationMaterialFile[],
  ) {
    return [
      'UKVisaCompass 申请准备包',
      '',
      `申请：${workflow.title}`,
      `签证路线：${workflow.route}`,
      `正式版本：V${workflow.version}`,
      `生成时间：${new Date().toLocaleString('zh-CN')}`,
      `包含材料文件：${files.length} 份`,
      '',
      '重要说明：',
      '1. 本准备包不是 GOV.UK 官方申请表。',
      '2. 本准备包不会替你向 UKVI 提交申请。',
      '3. 正式提交前请在 GOV.UK 官方系统重新核对所有信息和材料要求。',
      '4. 文件可能包含护照、银行流水等敏感信息，请仅发送给可信且获授权的人员。',
    ].join('\r\n');
  }

  private buildMissingReport(workflow: WorkflowSnapshot) {
    const lines = ['缺失和待确认事项', ''];
    const fields = workflow.fields.filter(
      (field) =>
        !String(field.value ?? '').trim() ||
        ['missing', 'uncertain', 'conflict'].includes(field.status ?? ''),
    );
    const materials = workflow.materials.filter(
      (material) =>
        material.requirement === 'required' &&
        !['ready', 'not_applicable'].includes(material.status ?? ''),
    );
    lines.push('申请信息：');
    if (!fields.length) lines.push('- 无');
    fields.forEach((field) =>
      lines.push(
        `- ${field.label || field.id || '未命名字段'}：${this.statusLabel(field.status)}`,
      ),
    );
    lines.push('', '必需材料：');
    if (!materials.length) lines.push('- 无');
    materials.forEach((material) =>
      lines.push(
        `- ${material.title || material.id || '未命名材料'}：${this.statusLabel(material.status)}`,
      ),
    );
    return lines.join('\r\n');
  }

  private buildPolicySourcesReport(workflow: WorkflowSnapshot) {
    const sources = this.collectPolicySources(workflow);
    return [
      'GOV.UK 政策来源',
      '',
      ...(sources.length
        ? sources.flatMap((source, index) => [
            `${index + 1}. ${source.title}`,
            `   ${source.url}`,
          ])
        : ['当前正式版本尚未记录政策来源。']),
    ].join('\r\n');
  }

  private collectPolicySources(workflow: WorkflowSnapshot) {
    const byUrl = new Map<string, { title: string; url: string }>();
    for (const material of workflow.materials) {
      for (const citation of material.citations ?? []) {
        const url = String(citation.url ?? '').trim();
        if (!/^https:\/\/(?:www\.)?gov\.uk\//i.test(url)) continue;
        byUrl.set(url, {
          title: String(citation.title || url),
          url,
        });
      }
    }
    return [...byUrl.values()];
  }

  private parseWorkflow(
    value: Record<string, unknown>,
    caseId: string,
  ): WorkflowSnapshot {
    const workflow = value as Partial<WorkflowSnapshot>;
    if (
      workflow.id !== caseId ||
      typeof workflow.title !== 'string' ||
      typeof workflow.route !== 'string' ||
      !Number.isInteger(workflow.version) ||
      !Array.isArray(workflow.fields) ||
      !Array.isArray(workflow.steps) ||
      !Array.isArray(workflow.materials)
    ) {
      throw new BadRequestException({
        code: 'invalid_workflow_snapshot',
        message: 'A valid workflow snapshot for this application is required.',
      });
    }
    return workflow as WorkflowSnapshot;
  }

  private parseForm(value: Record<string, unknown>): ApplicationFormSnapshot {
    const form = value as Partial<ApplicationFormSnapshot>;
    const valid =
      typeof form.title === 'string' &&
      Array.isArray(form.sections) &&
      form.sections.every(
        (section) =>
          Boolean(section) &&
          typeof section === 'object' &&
          typeof section.id === 'string' &&
          typeof section.title === 'string' &&
          Array.isArray(section.fields) &&
          section.fields.every(
            (field) =>
              Boolean(field) &&
              typeof field === 'object' &&
              typeof field.id === 'string' &&
              typeof field.label === 'string' &&
              typeof field.value === 'string' &&
              typeof field.required === 'boolean',
          ),
      );
    if (!valid) {
      throw new BadRequestException({
        code: 'invalid_application_form_snapshot',
        message: 'A valid application form snapshot is required.',
      });
    }
    return form as ApplicationFormSnapshot;
  }

  private publicMaterialFile(file: ApplicationMaterialFile) {
    return {
      id: file.id,
      caseId: file.caseId,
      materialId: file.materialId,
      originalName: file.originalName,
      mimeType: file.mimeType,
      size: file.size,
      sha256: file.sha256,
      scanStatus: file.scanStatus,
      createdAt: file.createdAt,
      updatedAt: file.updatedAt,
    };
  }

  private publicExport(record: ApplicationExportRecord) {
    const token = this.createDownloadToken(record);
    return {
      id: record.id,
      caseId: record.caseId,
      workflowVersion: record.workflowVersion,
      format: record.format,
      status: record.status,
      downloadName: record.downloadName,
      fileCount: record.fileCount,
      size: record.size,
      sha256: record.sha256,
      createdAt: record.createdAt,
      expiresAt: record.expiresAt,
      downloadPath: `/cases/${record.caseId}/exports/${record.id}/download?token=${encodeURIComponent(token)}`,
    };
  }

  private createDownloadToken(record: ApplicationExportRecord) {
    const expires = Math.floor(new Date(record.expiresAt).getTime() / 1000);
    const payload = `${record.id}.${record.userId}.${expires}`;
    const signature = createHmac('sha256', this.downloadSecret())
      .update(payload)
      .digest('base64url');
    return `${expires}.${signature}`;
  }

  private verifyDownloadToken(record: ApplicationExportRecord, token: string) {
    const [expiresValue, signature] = token.split('.');
    const expires = Number(expiresValue);
    if (!expiresValue || !signature || !Number.isFinite(expires)) {
      this.throwInvalidToken();
    }
    if (Date.now() >= expires * 1000) {
      throw new BadRequestException({
        code: 'export_download_expired',
        message: 'This export download link has expired. Generate it again.',
      });
    }
    const payload = `${record.id}.${record.userId}.${expires}`;
    const expected = createHmac('sha256', this.downloadSecret())
      .update(payload)
      .digest();
    const actual = Buffer.from(signature, 'base64url');
    if (
      actual.length !== expected.length ||
      !timingSafeEqual(actual, expected)
    ) {
      this.throwInvalidToken();
    }
  }

  private downloadSecret() {
    return (
      this.config.get<string>('EXPORT_DOWNLOAD_SECRET')?.trim() ||
      'development-export-secret-change-before-production'
    );
  }

  private resolveInsideStorage(...segments: string[]) {
    const target = resolve(this.storageRoot, ...segments);
    const prefix = this.storageRoot.endsWith(sep)
      ? this.storageRoot
      : `${this.storageRoot}${sep}`;
    if (target !== this.storageRoot && !target.startsWith(prefix)) {
      throw new BadRequestException({
        code: 'invalid_storage_path',
        message: 'The requested storage path is invalid.',
      });
    }
    return target;
  }

  private assertSafeSegment(value: string, label: string) {
    if (!/^[a-zA-Z0-9_-]{1,120}$/.test(value)) {
      throw new BadRequestException({
        code: `invalid_${label}`,
        message: `${label} is invalid.`,
      });
    }
  }

  async purgeCaseArtifacts(userId: string, caseId: string) {
    await this.assertOwnedCase(userId, caseId);
    const storedNames = await this.artifacts.listStoredNames(userId, caseId);
    await Promise.all(
      storedNames.map((storedName) =>
        unlink(this.resolveInsideStorage(...storedName.split('/'))).catch(
          (error: NodeJS.ErrnoException) => {
            if (error.code !== 'ENOENT') throw error;
          },
        ),
      ),
    );
    await Promise.all([
      rm(this.resolveInsideStorage('files', caseId), {
        recursive: true,
        force: true,
      }),
      rm(this.resolveInsideStorage('exports', caseId), {
        recursive: true,
        force: true,
      }),
    ]);
  }

  private async assertOwnedCase(userId: string, caseId: string) {
    this.assertSafeSegment(caseId, 'caseId');
    await this.casesService.getForUser(userId, caseId);
  }

  private detectFileType(buffer: Buffer) {
    if (buffer.subarray(0, 5).toString('ascii') === '%PDF-') {
      return { mimeType: 'application/pdf', extension: '.pdf' };
    }
    if (
      buffer.length >= 3 &&
      buffer[0] === 0xff &&
      buffer[1] === 0xd8 &&
      buffer[2] === 0xff
    ) {
      return { mimeType: 'image/jpeg', extension: '.jpg' };
    }
    if (
      buffer.length >= 8 &&
      buffer
        .subarray(0, 8)
        .equals(Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]))
    ) {
      return { mimeType: 'image/png', extension: '.png' };
    }
    if (
      buffer.length >= 12 &&
      buffer.subarray(0, 4).toString('ascii') === 'RIFF' &&
      buffer.subarray(8, 12).toString('ascii') === 'WEBP'
    ) {
      return { mimeType: 'image/webp', extension: '.webp' };
    }
    return undefined;
  }

  private sanitizeOriginalName(name: string) {
    const safe = basename(name || 'material')
      // eslint-disable-next-line no-control-regex
      .replace(/[\u0000-\u001f\u007f]/g, '')
      .replace(/[<>:"/\\|?*]/g, '_')
      .trim();
    return (safe || 'material').slice(0, 180);
  }

  private safeArchiveName(value: string) {
    return (
      value
        // eslint-disable-next-line no-control-regex
        .replace(/[<>:"/\\|?*\u0000-\u001f\u007f]/g, '_')
        .replace(/\s+/g, ' ')
        .trim()
        .slice(0, 100) || '未命名'
    );
  }

  private uniqueArchiveName(value: string, used: Set<string>) {
    let candidate = value;
    let index = 2;
    const extension = extname(value);
    const stem = extension ? value.slice(0, -extension.length) : value;
    while (used.has(candidate.toLowerCase())) {
      candidate = `${stem}-${index}${extension}`;
      index += 1;
    }
    used.add(candidate.toLowerCase());
    return candidate;
  }

  private sha256(buffer: Buffer) {
    return createHash('sha256').update(buffer).digest('hex');
  }

  private readPositiveNumber(key: string, fallback: number) {
    const value = Number(this.config.get<string>(key));
    return Number.isFinite(value) && value > 0 ? value : fallback;
  }

  private resolveReportFont() {
    const candidates = [
      this.config.get<string>('REPORT_FONT_PATH')?.trim(),
      'C:\\Windows\\Fonts\\NotoSansSC-VF.ttf',
      'C:\\Windows\\Fonts\\Deng.ttf',
      'C:\\Windows\\Fonts\\simhei.ttf',
      '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
      '/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc',
    ].filter((value): value is string => Boolean(value));
    return candidates.find((candidate) => existsSync(candidate));
  }

  private pdfSection(doc: PDFKit.PDFDocument, title: string) {
    this.ensurePdfSpace(doc, 70);
    doc.moveDown(0.8);
    doc.fillColor('#111111').fontSize(14).text(title);
    doc.moveDown(0.35);
  }

  private pdfKeyValue(doc: PDFKit.PDFDocument, label: string, value: string) {
    this.ensurePdfSpace(doc, 32);
    const startX = doc.page.margins.left;
    const startY = doc.y;
    const labelWidth = 82;
    const contentWidth =
      doc.page.width -
      doc.page.margins.left -
      doc.page.margins.right -
      labelWidth -
      10;
    doc.fontSize(9);
    const valueHeight = doc.heightOfString(value, {
      width: contentWidth,
    });
    doc
      .fillColor('#111111')
      .fontSize(9)
      .text(label, startX, startY, { width: labelWidth, lineBreak: false });
    doc.fillColor('#111111').text(value, startX + labelWidth + 10, startY, {
      width: contentWidth,
    });
    doc.y = startY + Math.max(11, valueHeight) + 4;
  }

  private pdfFormField(
    doc: PDFKit.PDFDocument,
    field: ApplicationFormFieldSnapshot,
  ) {
    const pageWidth =
      doc.page.width - doc.page.margins.left - doc.page.margins.right;
    const value = field.value.trim() || '未填写';
    doc.fontSize(10);
    const valueHeight = doc.heightOfString(value, {
      width: pageWidth - 24,
    });
    const fieldHeight = 28 + Math.max(14, valueHeight) + 12;
    this.ensurePdfSpace(doc, fieldHeight + 8);
    const startX = doc.page.margins.left;
    const startY = doc.y;

    doc
      .save()
      .roundedRect(startX, startY, pageWidth, fieldHeight, 4)
      .fillAndStroke('#F7F8FA', '#D9DEE7')
      .restore();
    doc
      .fillColor('#333333')
      .fontSize(9)
      .text(
        `${field.label}  ${field.required ? '必填' : '选填'}`,
        startX + 12,
        startY + 9,
        { width: pageWidth - 24 },
      );
    doc
      .fillColor(field.value.trim() ? '#111111' : '#777777')
      .fontSize(10)
      .text(value, startX + 12, startY + 28, {
        width: pageWidth - 24,
      });
    doc.y = startY + fieldHeight + 8;
  }

  private pdfBullet(doc: PDFKit.PDFDocument, value: string) {
    this.ensurePdfSpace(doc, 38);
    doc.fillColor('#111111').fontSize(9).text(`• ${value}`, {
      indent: 8,
      paragraphGap: 4,
    });
  }

  private ensurePdfSpace(doc: PDFKit.PDFDocument, required: number) {
    if (doc.y + required > doc.page.height - doc.page.margins.bottom) {
      doc.addPage();
    }
  }

  private statusLabel(status?: string) {
    const labels: Record<string, string> = {
      confirmed: '已确认',
      missing: '缺失',
      uncertain: '待确认',
      conflict: '存在冲突',
      not_started: '未开始',
      in_progress: '进行中',
      needs_review: '待审核',
      ready: '已就绪',
      completed: '已完成',
      blocked: '受阻',
      not_applicable: '不适用',
    };
    return labels[status ?? ''] ?? status ?? '未记录';
  }

  private async assertStoredFileExists(path: string) {
    try {
      await stat(path);
    } catch (error) {
      if ((error as NodeJS.ErrnoException).code === 'ENOENT') {
        this.throwFileNotFound();
      }
      throw error;
    }
  }

  private throwFileNotFound(): never {
    throw new NotFoundException({
      code: 'material_file_not_found',
      message: 'Material file not found.',
    });
  }

  private throwInvalidToken(): never {
    throw new BadRequestException({
      code: 'invalid_export_download_token',
      message: 'The export download token is invalid.',
    });
  }
}

class InMemoryApplicationArtifactsPersistence
  implements ApplicationArtifactsPersistence
{
  private readonly files: ApplicationMaterialFile[] = [];
  private readonly exports: ApplicationExportRecord[] = [];

  async listFiles(userId: string, caseId: string, materialId?: string) {
    return this.files
      .filter(
        (file) =>
          file.userId === userId &&
          file.caseId === caseId &&
          (!materialId || file.materialId === materialId),
      )
      .sort((a, b) => b.createdAt.localeCompare(a.createdAt));
  }

  async findFile(
    userId: string,
    caseId: string,
    materialId: string,
    fileId: string,
  ) {
    return (
      this.files.find(
        (file) =>
          file.id === fileId &&
          file.userId === userId &&
          file.caseId === caseId &&
          file.materialId === materialId,
      ) ?? null
    );
  }

  async saveFiles(files: ApplicationMaterialFile[]) {
    this.files.push(...files);
  }

  async deleteFile(fileId: string) {
    const index = this.files.findIndex((file) => file.id === fileId);
    if (index >= 0) this.files.splice(index, 1);
  }

  async listExports(userId: string, caseId: string) {
    return this.exports
      .filter((record) => record.userId === userId && record.caseId === caseId)
      .sort((a, b) => b.createdAt.localeCompare(a.createdAt));
  }

  async findExport(userId: string, caseId: string, exportId: string) {
    return (
      this.exports.find(
        (record) =>
          record.id === exportId &&
          record.userId === userId &&
          record.caseId === caseId &&
          record.status === 'ready',
      ) ?? null
    );
  }

  async saveExport(record: ApplicationExportRecord) {
    this.exports.push(record);
  }

  async listStoredNames(userId: string, caseId: string) {
    return [...this.files, ...this.exports]
      .filter((record) => record.userId === userId && record.caseId === caseId)
      .map((record) => record.storedName);
  }
}
