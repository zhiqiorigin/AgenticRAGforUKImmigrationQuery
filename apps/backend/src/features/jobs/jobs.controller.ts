import { Controller, Post, Get, Delete, Param, Query, Body, Logger } from '@nestjs/common';
import { JobsService } from './jobs.service';
import { CreateVectorizeJobDto } from './dto/create-vectorize-job.dto';
import { JobQueryDto } from './dto/job-query.dto';
import { IdParamDto } from '../../common/dto';

@Controller('jobs')
export class JobsController {
  private readonly logger = new Logger(JobsController.name);

  constructor(private readonly jobsService: JobsService) {}

  /**
   * 创建向量化任务
   * 使用 DTO 标准化 Body 输入
   */
  @Post('vectorize')
  async createVectorizeJob(@Body() dto: CreateVectorizeJobDto) {
    const job = await this.jobsService.createVectorizeJob(
      dto.fileId,
      dto.knowledgeBaseId,
    );

    // 标准化输出：由全局拦截器统一封装
    return {
      id: job.id,
      fileId: job.fileId,
      knowledgeBaseId: job.knowledgeBaseId,
      type: job.type,
      status: job.status,
      configSnapshot: job.configSnapshot,
      createdAt: job.createdAt,
    };
  }

  /**
   * 获取单个任务详情
   * 使用 DTO 标准化 Param 输入
   */
  @Get(':id')
  async getJob(@Param() params: IdParamDto) {
    const job = await this.jobsService.getJob(params.id);
    return job;
  }

  /**
   * 获取文件的所有任务
   */
  @Get('file/:fileId')
  async getFileJobs(@Param('fileId') fileId: string) {
    const jobs = await this.jobsService.getFileJobs(fileId);
    return jobs;
  }

  /**
   * 获取知识库的所有任务
   */
  @Get('knowledgebase/:knowledgeBaseId')
  async getKnowledgeBaseJobs(@Param('knowledgeBaseId') knowledgeBaseId: string) {
    const jobs = await this.jobsService.getKnowledgeBaseJobs(knowledgeBaseId);
    return {
      jobs,
    };
  }

  /**
   * 获取所有任务 (支持分页和过滤)
   * 使用 DTO 标准化 Query 输入
   */
  @Get()
  async getAllJobs(@Query() query: JobQueryDto) {
    const { page, limit, status, type } = query;

    const result = await this.jobsService.getAllJobs(page, limit, status, type);
    
    // 构建分页响应结构
    return {
      items: result.jobs,
      total: result.total,
      page,
      limit,
      totalPages: Math.ceil(result.total / limit),
    };
  }

  /**
   * 删除任务
   */
  @Delete(':id')
  async deleteJob(@Param() params: IdParamDto) {
    await this.jobsService.deleteJob(params.id);
  }
}