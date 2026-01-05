import { Controller, Post, Get, Delete, Param, Query, Body, Logger } from '@nestjs/common';
import { JobsService } from './jobs.service';
import { JobType, JobStatus } from './entities/job.entity';

@Controller('jobs')
export class JobsController {
  private readonly logger = new Logger(JobsController.name);

  constructor(private readonly jobsService: JobsService) {}

  /**
   * 创建向量化任务
   * 
   * @example
   * POST /jobs/vectorize
   * {
   *   "fileId": "file-123"
   * }
   * 
   * 或者：
   * {
   *   "fileId": "file-123",
   *   "knowledgeBaseId": "kb-456"  // 可选，用于验证
   * }
   */
  @Post('vectorize')
  async createVectorizeJob(
    @Body() body: {
      fileId: string;
      knowledgeBaseId?: string;  // 可选参数
    },
  ) {
    const job = await this.jobsService.createVectorizeJob(
      body.fileId,
      body.knowledgeBaseId,
    );

    return {
      success: true,
      job: {
        id: job.id,
        fileId: job.fileId,
        knowledgeBaseId: job.knowledgeBaseId,
        type: job.type,
        status: job.status,
        configSnapshot: job.configSnapshot,
        createdAt: job.createdAt,
      },
    };
  }

  /**
   * 获取单个任务详情
   */
  @Get(':jobId')
  async getJob(@Param('jobId') jobId: string) {
    const job = await this.jobsService.getJob(jobId);
    return {
      success: true,
      job,
    };
  }

  /**
   * 获取文件的所有任务
   */
  @Get('file/:fileId')
  async getFileJobs(@Param('fileId') fileId: string) {
    const jobs = await this.jobsService.getFileJobs(fileId);
    return {
      success: true,
      jobs,
    };
  }

  /**
   * 获取知识库的所有任务
   */
  @Get('knowledgebase/:knowledgeBaseId')
  async getKnowledgeBaseJobs(@Param('knowledgeBaseId') knowledgeBaseId: string) {
    const jobs = await this.jobsService.getKnowledgeBaseJobs(knowledgeBaseId);
    return {
      success: true,
      jobs,
    };
  }

  /**
   * 获取所有任务 (支持分页和过滤)
   */
  @Get()
  async getAllJobs(
    @Query('page') page: string = '1',
    @Query('limit') limit: string = '20',
    @Query('status') status?: JobStatus,
    @Query('type') type?: JobType,
  ) {
    const pageNum = parseInt(page, 10) || 1;
    const limitNum = parseInt(limit, 10) || 20;

    const result = await this.jobsService.getAllJobs(pageNum, limitNum, status, type);
    return {
      success: true,
      jobs: result.jobs,
      pagination: {
        page: pageNum,
        limit: limitNum,
        total: result.total,
        totalPages: Math.ceil(result.total / limitNum),
      },
    };
  }

  /**
   * 删除任务
   */
  @Delete(':jobId')
  async deleteJob(@Param('jobId') jobId: string) {
    await this.jobsService.deleteJob(jobId);
    return {
      success: true,
      message: 'Job deleted successfully',
    };
  }
}