import {
  Controller,
  Delete,
  Get,
  Param,
  Post,
  Query,
  Res,
  StreamableFile,
  UploadedFiles,
  UseInterceptors,
  Body,
} from '@nestjs/common';
import { FilesInterceptor } from '@nestjs/platform-express';
import { createReadStream } from 'fs';
import type { Response } from 'express';
import { CurrentUserContext } from '../auth/decorators/current-user.decorator';
import type { CurrentUser } from '../auth/types/current-user.type';
import { ApplicationFilesService } from './application-files.service';
import { CreateApplicationExportDto } from './dto/create-application-export.dto';

@Controller('cases/:caseId')
export class ApplicationFilesController {
  constructor(
    private readonly applicationFilesService: ApplicationFilesService,
  ) {}

  @Post('materials/:materialId/files')
  @UseInterceptors(
    FilesInterceptor('files', 10, {
      limits: {
        fileSize: 15 * 1024 * 1024,
        files: 10,
      },
    }),
  )
  uploadMaterialFiles(
    @CurrentUserContext() user: CurrentUser,
    @Param('caseId') caseId: string,
    @Param('materialId') materialId: string,
    @UploadedFiles() files: Express.Multer.File[] = [],
  ) {
    return this.applicationFilesService.uploadFiles(
      user.id,
      caseId,
      materialId,
      files,
    );
  }

  @Get('materials/files')
  listAllMaterialFiles(
    @CurrentUserContext() user: CurrentUser,
    @Param('caseId') caseId: string,
  ) {
    return this.applicationFilesService.listFiles(user.id, caseId);
  }

  @Get('materials/:materialId/files')
  listMaterialFiles(
    @CurrentUserContext() user: CurrentUser,
    @Param('caseId') caseId: string,
    @Param('materialId') materialId: string,
  ) {
    return this.applicationFilesService.listFiles(
      user.id,
      caseId,
      materialId,
    );
  }

  @Get('materials/:materialId/files/:fileId')
  async downloadMaterialFile(
    @CurrentUserContext() user: CurrentUser,
    @Param('caseId') caseId: string,
    @Param('materialId') materialId: string,
    @Param('fileId') fileId: string,
    @Res({ passthrough: true }) response: Response,
  ) {
    const result = await this.applicationFilesService.getMaterialDownload(
      user.id,
      caseId,
      materialId,
      fileId,
    );
    response.setHeader('Content-Type', result.file.mimeType);
    response.setHeader(
      'Content-Disposition',
      this.contentDisposition(result.file.originalName, 'inline'),
    );
    response.setHeader('Content-Length', String(result.file.size));
    response.setHeader('X-Content-Type-Options', 'nosniff');
    response.setHeader(
      'Content-Security-Policy',
      "default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline'",
    );
    return new StreamableFile(createReadStream(result.path));
  }

  @Delete('materials/:materialId/files/:fileId')
  deleteMaterialFile(
    @CurrentUserContext() user: CurrentUser,
    @Param('caseId') caseId: string,
    @Param('materialId') materialId: string,
    @Param('fileId') fileId: string,
  ) {
    return this.applicationFilesService.deleteFile(
      user.id,
      caseId,
      materialId,
      fileId,
    );
  }

  @Post('exports')
  createExport(
    @CurrentUserContext() user: CurrentUser,
    @Param('caseId') caseId: string,
    @Body() body: CreateApplicationExportDto,
  ) {
    return this.applicationFilesService.createExport(user.id, caseId, body);
  }

  @Get('exports')
  listExports(
    @CurrentUserContext() user: CurrentUser,
    @Param('caseId') caseId: string,
  ) {
    return this.applicationFilesService.listExports(user.id, caseId);
  }

  @Get('exports/:exportId/download')
  async downloadExport(
    @CurrentUserContext() user: CurrentUser,
    @Param('caseId') caseId: string,
    @Param('exportId') exportId: string,
    @Query('token') token: string,
    @Res({ passthrough: true }) response: Response,
  ) {
    const result = await this.applicationFilesService.getExportDownload(
      user.id,
      caseId,
      exportId,
      token,
    );
    response.setHeader(
      'Content-Type',
      result.export.format === 'pdf'
        ? 'application/pdf'
        : 'application/zip',
    );
    response.setHeader(
      'Content-Disposition',
      this.contentDisposition(result.export.downloadName, 'attachment'),
    );
    response.setHeader('Content-Length', String(result.export.size));
    response.setHeader('X-Content-Type-Options', 'nosniff');
    return new StreamableFile(createReadStream(result.path));
  }

  private contentDisposition(
    filename: string,
    disposition: 'inline' | 'attachment',
  ) {
    const fallback = filename
      .replace(/[^\x20-\x7e]/g, '_')
      .replace(/["\\]/g, '_');
    return `${disposition}; filename="${fallback}"; filename*=UTF-8''${encodeURIComponent(filename)}`;
  }
}
