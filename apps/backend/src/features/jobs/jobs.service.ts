import { Injectable, Logger, NotFoundException, Inject, forwardRef } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { JobEntity, JobType, JobStatus } from './entities/job.entity';
import { FilesService } from '../files/files.service';
import type {
  VectorizationService,
  ChunkOptions,
} from '../../core/vectorization/interfaces/vectorization.interface';

/**
 * 向量化任务配置
 */
export interface VectorizeJobConfig {
  /** 文本拆分配置 */
  chunking?: {
    chunkSize?: number;
    chunkOverlap?: number;
  };
  /** 嵌入模型配置 */
  embedding?: {
    provider?: string;
    model?: string;
  };
  /** 其他元数据 */
  metadata?: Record<string, any>;
}

@Injectable()
export class JobsService {
  private readonly logger = new Logger(JobsService.name);

  constructor(
    @InjectRepository(JobEntity)
    private jobRepository: Repository<JobEntity>,
    @Inject('VectorizationService')
    private vectorizationService: VectorizationService,
    @Inject(forwardRef(() => FilesService)) // 使用 forwardRef 注入
    private filesService: FilesService,
  ) {}

  /**
   * 创建向量化任务
   */
  async createVectorizeJob(
    resourceId: string,
    resourceType: string = 'file',
    config?: VectorizeJobConfig,
  ): Promise<JobEntity> {
    // 验证配置参数（可选）
    if (config) {
      this.validateVectorizeConfig(config);
    }

    // 创建任务记录
    const job = this.jobRepository.create({
      resourceId,
      resourceType,
      type: JobType.VECTORIZE,
      status: JobStatus.PENDING,
      config: config || null, // 明确处理 undefined -> null
    });

    const savedJob = await this.jobRepository.save(job);
    this.logger.log(
      `Vectorize job created: ${savedJob.id} for resource: ${resourceId}`,
    );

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

      // 获取任务配置，如果没有则使用默认配置
      const config: VectorizeJobConfig = job.config || {};

      // 构建切片选项
      const chunkOptions: ChunkOptions = {
        // 直接展开 chunking 配置，让 TextChunker 处理默认值
        ...config.chunking,
        metadata: {
          resource_type: job.resourceType,
          job_id: job.id,
          ...config.metadata,
        },
      };

      // 如果指定了嵌入模型，先切换模型
      // 注意：这个切换是全局的，如果有并发任务可能会有问题
      if (config.embedding?.provider && config.embedding?.model) {
        await this.vectorizationService.switchEmbeddingModel(
          config.embedding.provider,
          config.embedding.model,
        );
      }

      // 使用向量化服务处理整个流程：加载、切片、向量化、存储
      const { chunks } = await this.vectorizationService.processFile(
        file.storagePath,
        job.resourceId,
        file.originalName,
        chunkOptions,
      );

      // 更新任务状态为完成
      await this.updateJobStatus(job.id, JobStatus.DONE, {
        chunkCount: chunks.length,
        config: config, // 保存使用的配置
      });
    } catch (error) {
      // 更新任务状态为失败
      await this.updateJobStatus(
        job.id,
        JobStatus.FAILED,
        undefined,
        error.message,
      );
      throw error;
    }
  }

  /**
   * 验证向量化配置
   */
  private validateVectorizeConfig(config: VectorizeJobConfig): void {
    // 验证 chunkSize
    if (config.chunking?.chunkSize !== undefined) {
      if (
        config.chunking.chunkSize < 100 ||
        config.chunking.chunkSize > 10000
      ) {
        throw new Error('chunkSize must be between 100 and 10000');
      }
    }

    // 验证 chunkOverlap
    if (config.chunking?.chunkOverlap !== undefined) {
      if (
        config.chunking.chunkOverlap < 0 ||
        config.chunking.chunkOverlap >= (config.chunking.chunkSize || 1000)
      ) {
        throw new Error('chunkOverlap must be >= 0 and < chunkSize');
      }
    }

    // 验证 embedding provider
    if (config.embedding?.provider) {
      const validProviders = ['ollama', 'openai'];
      if (!validProviders.includes(config.embedding.provider)) {
        throw new Error(
          `Invalid embedding provider: ${config.embedding.provider}. Must be one of: ${validProviders.join(', ')}`,
        );
      }
    }

    // 验证 embedding model
    if (config.embedding?.model) {
      // 这里可以添加更具体的模型验证逻辑
      if (
        typeof config.embedding.model !== 'string' ||
        config.embedding.model.trim().length === 0
      ) {
        throw new Error('embedding model must be a non-empty string');
      }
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
  async getResourceJobs(
    resourceId: string,
    resourceType: string = 'file',
  ): Promise<JobEntity[]> {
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
        this.logger.log(
          `TODO: Delete vectors for job: ${jobId} (resource: ${job.resourceId})`,
        );
      } catch (error) {
        this.logger.warn(`Failed to delete vectors: ${error.message}`);
      }
    }

    await this.jobRepository.remove(job);
    this.logger.log(`Deleted job: ${jobId}`);
  }
}
