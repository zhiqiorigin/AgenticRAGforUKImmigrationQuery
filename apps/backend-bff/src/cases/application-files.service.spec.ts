import { BadRequestException, UnprocessableEntityException } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { mkdtemp, readFile, rm } from 'fs/promises';
import { tmpdir } from 'os';
import { join } from 'path';
import JSZip from 'jszip';
import pdfParse from 'pdf-parse';
import { ApplicationFilesService } from './application-files.service';
import type { ApplicationMalwareScannerService } from './application-malware-scanner.service';
import { CasesService } from './cases.service';

describe('ApplicationFilesService', () => {
  let storageRoot: string;
  let casesService: CasesService;
  let service: ApplicationFilesService;
  const scanner = {
    scan: jest.fn().mockResolvedValue('clean'),
  } as unknown as ApplicationMalwareScannerService;

  beforeEach(async () => {
    storageRoot = await mkdtemp(join(tmpdir(), 'ukvisa-material-files-'));
    casesService = new CasesService();
    service = new ApplicationFilesService(
      new ConfigService({
        APPLICATION_STORAGE_DIR: storageRoot,
        EXPORT_DOWNLOAD_SECRET: 'test-export-secret',
        REPORT_FONT_PATH: 'C:\\Windows\\Fonts\\NotoSansSC-VF.ttf',
      }),
      casesService,
      scanner,
    );
  });

  afterEach(async () => {
    const resolvedTempRoot = join(tmpdir(), 'ukvisa-material-files-');
    expect(storageRoot.startsWith(resolvedTempRoot)).toBe(true);
    await rm(storageRoot, { recursive: true, force: true });
    jest.clearAllMocks();
  });

  it('persists, lists, downloads, and deletes an owned material file', async () => {
    const visaCase = await casesService.create('user-1', { route: 'Student' });
    const png = Buffer.from([
      0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 0x01,
    ]);

    const uploaded = await service.uploadFiles(
      'user-1',
      visaCase.id,
      'passport',
      [
        {
          originalname: 'passport.png',
          mimetype: 'image/png',
          size: png.length,
          buffer: png,
        },
      ],
    );

    expect(uploaded).toHaveLength(1);
    expect(uploaded[0]).toEqual(
      expect.objectContaining({
        originalName: 'passport.png',
        scanStatus: 'clean',
      }),
    );
    expect(await service.listFiles('user-1', visaCase.id, 'passport')).toHaveLength(1);

    const download = await service.getMaterialDownload(
      'user-1',
      visaCase.id,
      'passport',
      uploaded[0].id,
    );
    expect(await readFile(download.path)).toEqual(png);

    await service.deleteFile(
      'user-1',
      visaCase.id,
      'passport',
      uploaded[0].id,
    );
    expect(await service.listFiles('user-1', visaCase.id, 'passport')).toHaveLength(0);
  });

  it('rejects a declared file type that does not match its signature', async () => {
    const visaCase = await casesService.create('user-1', { route: 'Student' });
    await expect(
      service.uploadFiles('user-1', visaCase.id, 'passport', [
        {
          originalname: 'passport.png',
          mimetype: 'image/png',
          size: 9,
          buffer: Buffer.from('%PDF-1.4\n'),
        },
      ]),
    ).rejects.toBeInstanceOf(UnprocessableEntityException);
  });

  it('generates a version-bound PDF and a ZIP containing uploaded originals', async () => {
    const visaCase = await casesService.create('user-1', { route: 'Student' });
    const pdfMaterial = Buffer.from('%PDF-1.4\nmaterial');
    await service.uploadFiles('user-1', visaCase.id, 'cas', [
      {
        originalname: 'CAS.pdf',
        mimetype: 'application/pdf',
        size: pdfMaterial.length,
        buffer: pdfMaterial,
      },
      {
        originalname: 'CAS-copy.pdf',
        mimetype: 'application/pdf',
        size: pdfMaterial.length,
        buffer: pdfMaterial,
      },
    ]);
    const workflow = {
      id: visaCase.id,
      title: '我的学生签证申请',
      route: 'Student visa',
      stage: 'preparing',
      version: 4,
      fields: [
        {
          id: 'nationality',
          label: '国籍',
          value: '中国',
          required: true,
          status: 'confirmed',
        },
      ],
      steps: [{ id: 'prepare', title: '准备材料', status: 'in_progress' }],
      materials: [
        {
          id: 'cas',
          title: 'CAS',
          category: '学习材料',
          requirement: 'required',
          status: 'ready',
          citations: [
            {
              title: 'Student visa documents',
              url: 'https://www.gov.uk/student-visa/documents-you-must-provide',
            },
          ],
        },
      ],
    };
    const form = {
      title: 'Student visa application form',
      sections: [
        {
          id: 'identity',
          title: 'Identity details',
          fields: [
            {
              id: 'nationality',
              label: 'Nationality',
              value: 'China',
              required: true,
            },
            {
              id: 'email',
              label: 'Email address',
              value: '',
              required: false,
            },
          ],
        },
      ],
    };

    const pdfExport = await service.createExport('user-1', visaCase.id, {
      format: 'pdf',
      workflowVersion: 4,
      workflow,
      form,
    });
    const pdfToken = new URL(`http://localhost${pdfExport.downloadPath}`).searchParams.get(
      'token',
    );
    const pdfDownload = await service.getExportDownload(
      'user-1',
      visaCase.id,
      pdfExport.id,
      pdfToken ?? '',
    );
    const pdfBytes = await readFile(pdfDownload.path);
    expect(pdfBytes.subarray(0, 4).toString()).toBe('%PDF');
    const pdfText = (await pdfParse(pdfBytes)).text;
    expect(pdfText).toContain('Student visa application form');
    expect(pdfText).toContain('Identity details');
    expect(pdfText).toContain('Nationality');
    expect(pdfText).toContain('China');
    expect(pdfText).toContain('Email address');
    expect(pdfText).not.toContain('提交前重点');
    expect(pdfText).not.toContain('材料准备清单');

    const zipExport = await service.createExport('user-1', visaCase.id, {
      format: 'zip',
      workflowVersion: 4,
      workflow,
      form,
      includeManifest: true,
    });
    const zipToken = new URL(`http://localhost${zipExport.downloadPath}`).searchParams.get(
      'token',
    );
    const zipDownload = await service.getExportDownload(
      'user-1',
      visaCase.id,
      zipExport.id,
      zipToken ?? '',
    );
    const zip = await JSZip.loadAsync(await readFile(zipDownload.path));
    const names = Object.keys(zip.files);

    expect(names).toContain('01-申请表.pdf');
    expect(names).toContain('附录/原始数据备份.json');
    expect(names).toContain('上传材料/CAS.pdf');
    expect(names).toContain('上传材料/CAS-2.pdf');
    expect(
      names
        .filter((name) => name.startsWith('上传材料/') && !zip.files[name].dir)
        .every((name) => name.split('/').length === 2),
    ).toBe(true);
  });

  it('rejects export snapshots from a different case or version', async () => {
    const visaCase = await casesService.create('user-1', { route: 'Student' });
    await expect(
      service.createExport('user-1', visaCase.id, {
        format: 'pdf',
        workflowVersion: 2,
        workflow: {
          id: 'another-case',
          title: 'Wrong case',
          route: 'Student',
          version: 1,
          fields: [],
          steps: [],
          materials: [],
        },
        form: {
          title: 'Application form',
          sections: [],
        },
      }),
    ).rejects.toBeInstanceOf(BadRequestException);
  });
});
