import {
  BadRequestException,
  Controller,
  Delete,
  Get,
  Param,
  Post,
  Res,
  StreamableFile,
  UploadedFile,
  UseInterceptors,
} from '@nestjs/common';
import { FileInterceptor } from '@nestjs/platform-express';
import type { Response } from 'express';
import { CurrentUserContext } from '../auth/decorators/current-user.decorator';
import type { CurrentUser } from '../auth/types/current-user.type';
import { ChatImagesService } from './chat-images.service';

@Controller('chat/images')
export class ChatImagesController {
  constructor(private readonly chatImagesService: ChatImagesService) {}

  @Post()
  @UseInterceptors(
    FileInterceptor('file', {
      limits: {
        fileSize: 4 * 1024 * 1024, // 4 MB — matches frontend compression limit
        files: 1,
      },
    }),
  )
  uploadImage(
    @CurrentUserContext() user: CurrentUser,
    @UploadedFile() file?: Express.Multer.File,
  ) {
    if (!file) {
      throw new BadRequestException(
        'No image file received. Use form field "file".',
      );
    }
    return this.chatImagesService.upload(user.id, file);
  }

  @Get(':fileId')
  async getImage(
    @CurrentUserContext() user: CurrentUser,
    @Param('fileId') fileId: string,
    @Res({ passthrough: true }) response: Response,
  ) {
    const result = await this.chatImagesService.getDownload(fileId, user.id);
    response.setHeader('Content-Type', result.record.mimeType);
    response.setHeader(
      'Content-Disposition',
      `inline; filename="${result.record.originalName}"`,
    );
    response.setHeader('Content-Length', result.record.size);
    response.setHeader('Cache-Control', 'private, max-age=86400, immutable');
    response.setHeader('X-Content-Type-Options', 'nosniff');
    return new StreamableFile(result.stream);
  }

  @Delete(':fileId')
  deleteImage(
    @CurrentUserContext() user: CurrentUser,
    @Param('fileId') fileId: string,
  ) {
    return this.chatImagesService.delete(fileId, user.id);
  }
}
