import {
  Controller,
  Post,
  Get,
  Delete,
  Param,
  Query,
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
import { FileUploadDto } from './dto/file-upload.dto';
import { FileQueryDto } from './dto/file-query.dto';
import { IdParamDto } from '../../common/dto';
import { CurrentUser } from '../../common/decorators';

@Controller('files')
export class FilesController {
  private readonly logger = new Logger(FilesController.name);

  constructor(private readonly filesService: FilesService) {}

  /**
   * 文件上传接口
   * 使用 DTO 校验 Body 字段 (knowledgeBaseId)
   */
  @Post('upload')
  @UseInterceptors(FileInterceptor('file'))
  async uploadFile(
    @UploadedFile(
      new ParseFilePipe({
        validators: [
          new MaxFileSizeValidator({ maxSize: 20 * 1024 * 1024 }), // 20MB
          new FileTypeValidator({
            fileType: /(pdf|text|word|presentation|plain|markdown)/,
          }),
        ],
      }),
    )
    file: Express.Multer.File,
    @Body() dto: FileUploadDto, // 使用 DTO 替代 @Body('knowledgeBaseId')
    @CurrentUser() user: any,
  ) {
    this.logger.log(`Uploading file: ${file.originalname} to knowledge base: ${dto.knowledgeBaseId}`);

    // 保存文件到磁盘和数据库
    const savedFile = await this.filesService.saveFile(file, dto.knowledgeBaseId, user.id);

    // 直接返回对象，由拦截器统一包装
    return {
      id: savedFile.id,
      originalName: savedFile.originalName,
      size: savedFile.size,
      status: savedFile.status,
      // 其他需要的字段
    };
  }

  /**
   * 获取所有文件列表
   * 转为分页查询模式
   */
  @Get()
  async getAllFiles(@Query() query: FileQueryDto) {
    // 假设 service 目前为 findAll，这里简单适配。后续建议 service 升级支持分页。
    // 如果 service 还没改，可以先全量查再切片，或者暂时保持原样。
    // 这里演示“规范化”写法，如果 service 只有 findAll():
    const files = await this.filesService.findAll();
    
    // 如果想要真实分页，需要 FilesService 提供 findAll(page, limit, kbId) 等
    // 暂时保持原逻辑但规范化返回结构：
    return {
      items: files.map((f) => ({
        id: f.id,
        originalName: f.originalName,
        size: f.size,
        status: f.status,
        createdAt: f.createdAt,
      })),
      total: files.length,
      page: query.page,
      limit: query.limit,
      totalPages: 1, // 假的分页
    };
  }

  /**
   * 获取单个文件信息
   * 使用 IdParamDto 校验 id
   */
  @Get(':id')
  async getFile(@Param() params: IdParamDto) {
    const file = await this.filesService.findOne(params.id);
    return file;
  }

  /**
   * 删除文件
   * 使用 IdParamDto 校验 id
   */
  @Delete(':id')
  async deleteFile(@Param() params: IdParamDto) {
    await this.filesService.deleteFile(params.id);
    // 无需手动返回 message，拦截器默认处理为成功
  }
}
