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
  ) {
    this.logger.log(`Uploading file: ${file.originalname}`);

    // 保存文件到磁盘和数据库
    const savedFile = await this.filesService.saveFile(file);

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
   * 创建向量化任务
   */
  @Post(':id/vectorize')
  async createVectorizeJob(@Param('id') id: string) {
    const job = await this.filesService.createVectorizeJob(id);
    return {
      success: true,
      job: {
        id: job.id,
        fileId: job.fileId,
        type: job.type,
        status: job.status,
        createdAt: job.createdAt,
      },
    };
  }

  /**
   * 获取文件的所有任务
   */
  @Get(':id/jobs')
  async getFileJobs(@Param('id') id: string) {
    const jobs = await this.filesService.getFileJobs(id);
    return {
      success: true,
      jobs,
    };
  }

  /**
   * 获取单个任务详情
   */
  @Get('jobs/:jobId')
  async getJob(@Param('jobId') jobId: string) {
    const job = await this.filesService.getJob(jobId);
    return {
      success: true,
      job,
    };
  }
}
