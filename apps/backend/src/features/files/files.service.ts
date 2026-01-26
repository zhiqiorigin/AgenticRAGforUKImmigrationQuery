import { Injectable, Logger, NotFoundException, Inject, forwardRef } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { FileEntity, FileStatus } from './entities/file.entity';
import { JobsService } from '../jobs/jobs.service';
import type { StorageService } from './storage/storage.interface';

@Injectable()
export class FilesService {
  private readonly logger = new Logger(FilesService.name);

  constructor(
    @InjectRepository(FileEntity)
    private fileRepository: Repository<FileEntity>,
    @Inject(forwardRef(() => JobsService)) // 使用 forwardRef 注入
    private jobsService: JobsService,
    @Inject('STORAGE_SERVICE') private storageService: StorageService,
  ) {}

  /**
   * 保存文件到存储
   */
  async saveFile(file: Express.Multer.File, knowledgeBaseId: string, userId: string): Promise<FileEntity> {
    const timestamp = Date.now();
    const filename = `${timestamp}-${file.originalname}`;

    // Construct storage key with isolation: user_id/kb_id/filename
    const storageKey = `${userId}/${knowledgeBaseId}/${filename}`;

    // 使用存储服务上传文件
    const storagePath = await this.storageService.upload(file, storageKey);

    // 保存记录到数据库
    const fileEntity = this.fileRepository.create({
      filename,
      originalName: file.originalname,
      mimeType: file.mimetype,
      size: file.size,
      storagePath,
      status: FileStatus.UPLOADED,
      knowledgeBaseId,
    });

    const savedFile = await this.fileRepository.save(fileEntity);
    this.logger.log(`File saved: ${savedFile.id} - ${file.originalname} for knowledge base: ${knowledgeBaseId}`);
    return savedFile;
  }

  /**
   * 获取文件信息
   */
  async findOne(id: string): Promise<FileEntity> {
    const file = await this.fileRepository.findOne({ where: { id } });
    if (!file) {
      throw new NotFoundException(`File not found: ${id}`);
    }
    return file;
  }

  /**
   * 获取所有文件列表
   */
  async findAll(): Promise<FileEntity[]> {
    return this.fileRepository.find({
      order: { createdAt: 'DESC' },
    });
  }

  /**
   * 删除文件 (物理删除 + 数据库删除)
   */
  async deleteFile(id: string): Promise<void> {
    const file = await this.findOne(id);

    // 1. 删除相关的作业调度
    try {
      const jobs = await this.jobsService.getFileJobs(id);
      for (const job of jobs) {
        await this.jobsService.deleteJob(job.id);
      }
      if (jobs.length > 0) {
        this.logger.log(`Deleted ${jobs.length} jobs for file: ${id}`);
      }
    } catch (error) {
      this.logger.warn(`Failed to delete jobs for file: ${error.message}`);
    }

    // 2. 删除存储文件
    try {
      await this.storageService.delete(file.storagePath);
      this.logger.log(`Deleted file from storage: ${file.storagePath}`);
    } catch (error) {
      this.logger.warn(`Failed to delete file from storage: ${error.message}`);
    }

    // 3. 删除数据库记录
    await this.fileRepository.remove(file);
    this.logger.log(`Deleted file record: ${id}`);
  }
}
