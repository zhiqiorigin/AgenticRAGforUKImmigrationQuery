import { Controller, Post, Get, Delete, Param, Query, Logger } from '@nestjs/common';
import { JobsService } from './jobs.service';
import { JobType, JobStatus } from './entities/job.entity';

@Controller('jobs')
export class JobsController {
  private readonly logger = new Logger(JobsController.name);

  constructor(private readonly jobsService: JobsService) {}

  /**
   * 创建向量化任务
   */
  @Post('vectorize/:resourceId')
  async createVectorizeJob(@Param('resourceId') resourceId: string) {
    const job = await this.jobsService.createVectorizeJob(resourceId);
    return {
      success: true,
      job: {
        id: job.id,
        resourceId: job.resourceId,
        resourceType: job.resourceType,
        type: job.type,
        status: job.status,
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
   * 获取资源的所有任务
   */
  @Get('resource/:resourceId')
  async getResourceJobs(@Param('resourceId') resourceId: string) {
    const jobs = await this.jobsService.getResourceJobs(resourceId);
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