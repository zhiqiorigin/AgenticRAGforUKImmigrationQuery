import {
  Controller,
  Post,
  Get,
  Delete,
  Param,
  UseInterceptors,
  UploadedFile,
  Logger,
  ParseFilePipe,
  MaxFileSizeValidator,
  FileTypeValidator,
  Body,
} from '@nestjs/common';
import { FileInterceptor } from '@nestjs/platform-express';
import { FilesService } from './files.service';
@Controller('files')
export class FilesController {
  private readonly logger = new Logger(FilesController.name);

  constructor(private readonly filesService: FilesService) {}

  /**
   * 文件上传接口
   */
  @Post('upload')
  @UseInterceptors(FileInterceptor('file'))
  async uploadFile(
    @UploadedFile(
      new ParseFilePipe({
        validators: [
          new MaxFileSizeValidator({ maxSize: 10 * 1024 * 1024 }), // 10MB
          new FileTypeValidator({
            fileType: /(pdf|txt|md|doc|docx)$/,
          }),
        ],
      }),
    )
    file: Express.Multer.File,
    @Body('knowledgeBaseId') knowledgeBaseId: string,
  ) {
    this.logger.log(`Uploading file: ${file.originalname} to knowledge base: ${knowledgeBaseId}`);

    // 保存文件到磁盘和数据库
    const savedFile = await this.filesService.saveFile(file, knowledgeBaseId);

    return {
      success: true,
      file: {
        id: savedFile.id,
        originalName: savedFile.originalName,
        size: savedFile.size,
        status: savedFile.status,
      },
    };
  }

  /**
   * 获取所有文件列表
   */
  @Get()
  async getAllFiles() {
    const files = await this.filesService.findAll();
    return {
      success: true,
      count: files.length,
      files: files.map((f) => ({
        id: f.id,
        originalName: f.originalName,
        size: f.size,
        status: f.status,
        createdAt: f.createdAt,
      })),
    };
  }

  /**
   * 获取单个文件信息
   */
  @Get(':id')
  async getFile(@Param('id') id: string) {
    const file = await this.filesService.findOne(id);
    return {
      success: true,
      file,
    };
  }

  /**
   * 删除文件
   */
  @Delete(':id')
  async deleteFile(@Param('id') id: string) {
    await this.filesService.deleteFile(id);
    return {
      success: true,
      message: 'File deleted successfully',
    };
  }
}
