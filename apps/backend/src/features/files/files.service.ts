import { Injectable, Logger, NotFoundException, Inject } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { FileEntity, FileStatus } from './entities/file.entity';
import { FileJobEntity, JobType, JobStatus } from './entities/file-job.entity';
import { RagDocumentService } from '../../core/rag/services/rag-document.service';
import type { StorageService } from './storage/storage.interface';

@Injectable()
export class FilesService {
  private readonly logger = new Logger(FilesService.name);

  constructor(
    @InjectRepository(FileEntity)
    private fileRepository: Repository<FileEntity>,
    @InjectRepository(FileJobEntity)
    private jobRepository: Repository<FileJobEntity>,
    private ragDocumentService: RagDocumentService,
    @Inject('STORAGE_SERVICE') private storageService: StorageService,
  ) {}

  /**
   * 保存文件到存储
   */
  async saveFile(file: Express.Multer.File): Promise<FileEntity> {
    const timestamp = Date.now();
    const filename = `${timestamp}-${file.originalname}`;

    // 使用存储服务上传文件
    const storagePath = await this.storageService.upload(file, filename);

    // 保存记录到数据库
    const fileEntity = this.fileRepository.create({
      filename,
      originalName: file.originalname,
      mimeType: file.mimetype,
      size: file.size,
      storagePath,
      status: FileStatus.UPLOADED,
    });

    const savedFile = await this.fileRepository.save(fileEntity);
    this.logger.log(`File saved: ${savedFile.id} - ${file.originalname}`);

    return savedFile;
  }

  /**
   * 创建向量化任务
   */
  async createVectorizeJob(fileId: string): Promise<FileJobEntity> {
    const file = await this.findOne(fileId);

    // 创建任务记录
    const job = this.jobRepository.create({
      fileId,
      type: JobType.VECTORIZE,
      status: JobStatus.PENDING,
    });

    const savedJob = await this.jobRepository.save(job);
    this.logger.log(`Vectorize job created: ${savedJob.id} for file: ${fileId}`);

    // 异步处理任务
    this.processVectorizeJob(savedJob).catch((error) => {
      this.logger.error(`Vectorize job failed: ${savedJob.id}`, error);
    });

    return savedJob;
  }

  /**
   * 异步处理向量化任务
   */
  private async processVectorizeJob(job: FileJobEntity): Promise<void> {
    try {
      // 更新任务状态为处理中
      await this.updateJobStatus(job.id, JobStatus.PROCESSING);

      const file = await this.findOne(job.fileId);

      // 调用 RAG 服务进行向量化
      const chunkCount = await this.ragDocumentService.processFile(
        file.id,
        file.storagePath,
        file.originalName,
      );

      // 更新任务状态为完成
      await this.updateJobStatus(job.id, JobStatus.DONE, { chunkCount });
    } catch (error) {
      // 更新任务状态为失败
      await this.updateJobStatus(job.id, JobStatus.FAILED, undefined, error.message);
      throw error;
    }
  }

  /**
   * 更新任务状态
   */
  async updateJobStatus(
    id: string,
    status: JobStatus,
    resultData?: any,
    errorMessage?: string,
  ): Promise<FileJobEntity> {
    const job = await this.jobRepository.findOne({ where: { id } });
    if (!job) {
      throw new NotFoundException(`Job not found: ${id}`);
    }

    job.status = status;
    if (resultData) job.resultData = resultData;
    if (errorMessage) job.errorMessage = errorMessage;

    return this.jobRepository.save(job);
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

    // 1. 删除相关任务（如果有完成的向量化任务，清理向量数据）
    const jobs = await this.jobRepository.find({ where: { fileId: id } });
    const hasCompletedVectorizeJob = jobs.some(
      (job) => job.type === JobType.VECTORIZE && job.status === JobStatus.DONE,
    );

    if (hasCompletedVectorizeJob) {
      try {
        await this.ragDocumentService.deleteFileVectors(id);
        this.logger.log(`Deleted vectors for file: ${id}`);
      } catch (error) {
        this.logger.warn(`Failed to delete vectors: ${error.message}`);
      }
    }

    await this.jobRepository.delete({ fileId: id });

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

  /**
   * 获取文件的所有任务
   */
  async getFileJobs(fileId: string): Promise<FileJobEntity[]> {
    return this.jobRepository.find({
      where: { fileId },
      order: { createdAt: 'DESC' },
    });
  }

  /**
   * 获取单个任务详情
   */
  async getJob(jobId: string): Promise<FileJobEntity> {
    const job = await this.jobRepository.findOne({
      where: { id: jobId },
      relations: ['file'], // 包含文件信息
    });
    if (!job) {
      throw new NotFoundException(`Job not found: ${jobId}`);
    }
    return job;
  }

  /**
   * 获取所有任务列表（分页）
   */
  async getAllJobs(
    pagination: { skip: number; take: number },
    filters?: { type?: string; status?: string }
  ): Promise<{ jobs: FileJobEntity[]; total: number; hasMore: boolean }> {
    const where: any = {};

    if (filters?.type) {
      where.type = filters.type;
    }
    if (filters?.status) {
      where.status = filters.status;
    }

    const [jobs, total] = await this.jobRepository.findAndCount({
      where,
      relations: ['file'],
      order: { createdAt: 'DESC' },
      skip: pagination.skip,
      take: pagination.take,
    });

    const hasMore = total > pagination.skip + pagination.take;

    return { jobs, total, hasMore };
  }
}
