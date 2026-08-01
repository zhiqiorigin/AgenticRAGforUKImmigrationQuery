import { StreamableFile } from '@nestjs/common';
import type { Response } from 'express';
import { ApplicationFilesController } from './application-files.controller';
import type { ApplicationFilesService } from './application-files.service';

describe('ApplicationFilesController', () => {
  const user = {
    id: 'user-1',
    email: 'user@example.com',
    name: 'User',
    roles: [],
  };

  it('forwards the authenticated owner and material scope on upload', async () => {
    const uploadFiles = jest.fn().mockResolvedValue([{ id: 'file-1' }]);
    const controller = new ApplicationFilesController({
      uploadFiles,
    } as unknown as ApplicationFilesService);
    const files = [
      {
        originalname: 'passport.png',
        mimetype: 'image/png',
        size: 8,
        buffer: Buffer.from('content'),
      },
    ] as Express.Multer.File[];

    await expect(
      controller.uploadMaterialFiles(user, 'case-1', 'passport', files),
    ).resolves.toEqual([{ id: 'file-1' }]);
    expect(uploadFiles).toHaveBeenCalledWith(
      'user-1',
      'case-1',
      'passport',
      files,
    );
  });

  it('sets safe inline response headers for material preview', async () => {
    const getMaterialDownload = jest.fn().mockResolvedValue({
      file: {
        originalName: '护照.png',
        mimeType: 'image/png',
        size: 42,
      },
      path: __filename,
    });
    const controller = new ApplicationFilesController({
      getMaterialDownload,
    } as unknown as ApplicationFilesService);
    const setHeader = jest.fn();
    const response = { setHeader } as unknown as Response;

    const result = await controller.downloadMaterialFile(
      user,
      'case-1',
      'passport',
      'file-1',
      response,
    );

    expect(result).toBeInstanceOf(StreamableFile);
    expect(getMaterialDownload).toHaveBeenCalledWith(
      'user-1',
      'case-1',
      'passport',
      'file-1',
    );
    expect(setHeader).toHaveBeenCalledWith('X-Content-Type-Options', 'nosniff');
    expect(setHeader).toHaveBeenCalledWith(
      'Content-Disposition',
      expect.stringContaining("filename*=UTF-8''"),
    );
  });
});
