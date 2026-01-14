import { Injectable, Logger, NotFoundException, Inject, forwardRef } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { JobEntity, JobType, JobStatus } from './entities/job.entity';
import { FilesService } from '../files/files.service';
import { KnowledgeBaseService } from '../knowledgeBase/knowledgeBase.service';
import type {
  VectorizationService,
  ChunkOptions,
} from '../../core/vectorization/interfaces/vectorization.interface';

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
    @Inject(forwardRef(() => KnowledgeBaseService))
    private knowledgeBaseService: KnowledgeBaseService,
  ) {}

  /**
   * 创建向量化任务
   * @param fileId 文件ID
   * @param knowledgeBaseId 可选的知识库ID，如果不提供则从文件记录中自动获取
   */
  async createVectorizeJob(
    fileId: string,
    knowledgeBaseId?: string,
  ): Promise<JobEntity> {
    // 获取文件信息
    const file = await this.filesService.findOne(fileId);
    console.log(file.knowledgeBaseId)
    // 如果没有提供 knowledgeBaseId，从文件记录中获取
    const targetKnowledgeBaseId = knowledgeBaseId || file.knowledgeBaseId;

    // 确保 knowledgeBaseId 不为空
    if (!targetKnowledgeBaseId) {
      throw new Error(`File ${fileId} does not belong to any knowledge base. Please provide knowledgeBaseId explicitly or ensure the file is properly associated with a knowledge base.`);
    }

    // 获取知识库配置作为快照
    const knowledgeBase = await this.knowledgeBaseService.findOne(targetKnowledgeBaseId);
    const configSnapshot = {
      embedding: knowledgeBase.embeddingConfig,
      chunk: knowledgeBase.defaultChunkConfig,
      vectorNamespace: knowledgeBase.vectorNamespace,
    };

    // 创建任务记录
    const job = this.jobRepository.create({
      fileId,
      knowledgeBaseId: targetKnowledgeBaseId,
      type: JobType.VECTORIZE,
      status: JobStatus.CREATED,
      configSnapshot,
    });

    const savedJob = await this.jobRepository.save(job);
    this.logger.log(
      `Vectorize job created: ${savedJob.id} for file: ${fileId} in KB: ${knowledgeBaseId}`,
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
      // 更新任务状态为队列中
      await this.updateJobStatus(job.id, JobStatus.QUEUED);

      // 设置开始时间
      job.startedAt = new Date();
      await this.jobRepository.save(job);

      // 获取文件信息
      const file = await this.filesService.findOne(job.fileId);

      // 使用配置快照
      const config = job.configSnapshot;

      // 构建切片选项
      const chunkOptions: ChunkOptions = {
        chunkSize: config.chunk.chunkSize,
        chunkOverlap: config.chunk.chunkOverlap,
        metadata: {
          file_id: job.fileId,
          knowledge_base_id: job.knowledgeBaseId,
          job_id: job.id,
        },
      };

      // 如果指定了嵌入模型，先切换模型
      if (config.embedding?.provider && config.embedding?.model) {
        await this.vectorizationService.switchEmbeddingModel(
          config.embedding.provider,
          config.embedding.model,
        );
      }

      // 使用向量化服务处理整个流程：加载、切片、向量化、存储
      const { chunks } = await this.vectorizationService.processFile(
        file.storagePath,
        job.fileId,
        file.originalName,
        chunkOptions,
        config.vectorNamespace,
      );

      // 更新任务状态为完成
      job.finishedAt = new Date();
      job.resultData = {
        chunkCount: chunks.length,
        vectorCount: chunks.length, // 假设每个chunk产生一个向量
        durationMs: job.finishedAt.getTime() - job.startedAt.getTime(),
      };
      await this.updateJobStatus(job.id, JobStatus.DONE, job.resultData);
    } catch (error) {
      if (job.retryCount < 3) {
        job.retryCount++;
        this.logger.warn(`Job ${job.id} failed, retrying (${job.retryCount}/3)... Error: ${error.message}`);
        await this.jobRepository.save(job);
        
        // 简单的指数退避重试 (1s, 2s, 4s)
        const delay = Math.pow(2, job.retryCount - 1) * 1000;
        setTimeout(() => {
           this.processVectorizeJob(job).catch(err => this.logger.error(`Retry failed for job ${job.id}`, err));
        }, delay);
        
        return; 
      }

      // 更新任务状态为失败
      job.finishedAt = new Date();
      await this.updateJobStatus(
        job.id,
        JobStatus.FAILED,
        undefined,
        `Failed after ${job.retryCount} retries. Error: ${error.message}`,
      );
      // throw error; // Don't throw here, as it's an async background process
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

    if (status === JobStatus.FAILED && job.retryCount < 3) {
      job.retryCount += 1;
      // 可以在这里添加重试逻辑
    }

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
   * 获取文件的所有任务
   */
  async getFileJobs(fileId: string): Promise<JobEntity[]> {
    return this.jobRepository.find({
      where: { fileId },
      order: { createdAt: 'DESC' },
    });
  }

  /**
   * 获取知识库的所有任务
   */
  async getKnowledgeBaseJobs(knowledgeBaseId: string): Promise<JobEntity[]> {
    return this.jobRepository.find({
      where: { knowledgeBaseId },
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
        // 使用 configSnapshot 中的 vectorNamespace，如果不存在则使用默认值
        const vectorNamespace = job.configSnapshot?.vectorNamespace;
        
        // 根据 file_id 删除向量
        await this.vectorizationService.deleteDocumentsByMetadata(
          { file_id: job.fileId },
          vectorNamespace
        );
        
        this.logger.log(
          `Deleted vectors for job: ${jobId} (file: ${job.fileId}, namespace: ${vectorNamespace || 'default'})`,
        );
      } catch (error) {
        this.logger.warn(`Failed to delete vectors: ${error.message}`);
      }
    }

    await this.jobRepository.remove(job);
    this.logger.log(`Deleted job: ${jobId}`);
  }
}
