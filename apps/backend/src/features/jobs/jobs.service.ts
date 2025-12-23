import { Injectable, Logger, NotFoundException, Inject } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { JobEntity, JobType, JobStatus } from './entities/job.entity';
import { FilesService } from '../files/files.service';
import type { VectorizationService, DocumentChunk } from '../../core/vectorization/interfaces/vectorization.interface';
import { RecursiveCharacterTextSplitter } from '@langchain/textsplitters';
import * as fs from 'fs/promises';

@Injectable()
export class JobsService {
  private readonly logger = new Logger(JobsService.name);

  constructor(
    @InjectRepository(JobEntity)
    private jobRepository: Repository<JobEntity>,
    @Inject('VectorizationService')
    private vectorizationService: VectorizationService,
    private filesService: FilesService,
  ) {}

  /**
   * 创建向量化任务
   */
  async createVectorizeJob(resourceId: string, resourceType: string = 'file'): Promise<JobEntity> {
    // 创建任务记录
    const job = this.jobRepository.create({
      resourceId,
      resourceType,
      type: JobType.VECTORIZE,
      status: JobStatus.PENDING,
    });

    const savedJob = await this.jobRepository.save(job);
    this.logger.log(`Vectorize job created: ${savedJob.id} for resource: ${resourceId}`);

    // 异步处理任务
    this.processVectorizeJob(savedJob).catch((error) => {
      this.logger.error(`Vectorize job failed: ${savedJob.id}`, error);
    });

    return savedJob;
  }

  /**
   * 异步处理向量化任务
   */
  private async processVectorizeJob(job: JobEntity): Promise<void> {
    try {
      // 更新任务状态为处理中
      await this.updateJobStatus(job.id, JobStatus.PROCESSING);

      // 获取文件信息
      const file = await this.filesService.findOne(job.resourceId);

      // 1. 读取文件内容
      const content = await this.loadFileContent(file.storagePath);

      // 2. 文本切片
      const chunks = await this.splitText(content);
      this.logger.log(`Split into ${chunks.length} chunks`);

      // 3. 创建文档块对象，附加元数据
      const documentChunks: DocumentChunk[] = chunks.map((chunk, index) => ({
        id: `${job.resourceId}_chunk_${index}`,
        content: chunk,
        metadata: {
          resource_id: job.resourceId,
          resource_type: job.resourceType,
          original_name: file.originalName,
          chunk_index: index,
          total_chunks: chunks.length,
          processed_at: new Date().toISOString(),
        },
      }));

      // 4. 向量化并存储
      await this.vectorizationService.addDocuments(documentChunks);

      // 更新任务状态为完成
      await this.updateJobStatus(job.id, JobStatus.DONE, { chunkCount: chunks.length });
    } catch (error) {
      // 更新任务状态为失败
      await this.updateJobStatus(job.id, JobStatus.FAILED, undefined, error.message);
      throw error;
    }
  }

  /**
   * 读取文件内容
   */
  private async loadFileContent(filePath: string): Promise<string> {
    try {
      const content = await fs.readFile(filePath, 'utf-8');
      return content;
    } catch (error) {
      this.logger.error(`Failed to read file: ${filePath}`, error);
      throw new Error(`Failed to read file content: ${error.message}`);
    }
  }

  /**
   * 文本切片
   */
  private async splitText(content: string): Promise<string[]> {
    const splitter = new RecursiveCharacterTextSplitter({
      chunkSize: 1000,
      chunkOverlap: 200,
    });

    const chunks = await splitter.splitText(content);
    return chunks;
  }

  /**
   * 更新任务状态
   */
  async updateJobStatus(
    id: string,
    status: JobStatus,
    resultData?: any,
    errorMessage?: string,
  ): Promise<JobEntity> {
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
   * 获取单个任务详情
   */
  async getJob(jobId: string): Promise<JobEntity> {
    const job = await this.jobRepository.findOne({ where: { id: jobId } });
    if (!job) {
      throw new NotFoundException(`Job not found: ${jobId}`);
    }
    return job;
  }

  /**
   * 获取资源的所有任务
   */
  async getResourceJobs(resourceId: string, resourceType: string = 'file'): Promise<JobEntity[]> {
    return this.jobRepository.find({
      where: { resourceId, resourceType },
      order: { createdAt: 'DESC' },
    });
  }

  /**
   * 获取所有任务 (支持分页和过滤)
   */
  async getAllJobs(
    page: number = 1,
    limit: number = 20,
    status?: JobStatus,
    type?: JobType,
  ): Promise<{ jobs: JobEntity[]; total: number }> {
    const queryBuilder = this.jobRepository.createQueryBuilder('job');

    if (status) {
      queryBuilder.andWhere('job.status = :status', { status });
    }

    if (type) {
      queryBuilder.andWhere('job.type = :type', { type });
    }

    queryBuilder
      .orderBy('job.createdAt', 'DESC')
      .skip((page - 1) * limit)
      .take(limit);

    const [jobs, total] = await queryBuilder.getManyAndCount();

    return { jobs, total };
  }

  /**
   * 删除任务
   */
  async deleteJob(jobId: string): Promise<void> {
    const job = await this.jobRepository.findOne({ where: { id: jobId } });
    if (!job) {
      throw new NotFoundException(`Job not found: ${jobId}`);
    }

    // 如果是向量化任务且已完成，需要清理向量数据
    if (job.type === JobType.VECTORIZE && job.status === JobStatus.DONE) {
      try {
        // 删除所有相关的向量文档
        // 向量文档ID格式为: ${resourceId}_chunk_${index}
        // 这里需要获取所有相关的文档ID，但目前VectorizationService没有提供按前缀删除的方法
        // TODO: 需要在VectorizationService中添加按资源ID删除文档的方法
        this.logger.log(`TODO: Delete vectors for job: ${jobId} (resource: ${job.resourceId})`);
      } catch (error) {
        this.logger.warn(`Failed to delete vectors: ${error.message}`);
      }
    }

    await this.jobRepository.remove(job);
    this.logger.log(`Deleted job: ${jobId}`);
  }
}