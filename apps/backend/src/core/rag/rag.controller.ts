import {
  Controller,
  Post,
  Body,
  UseGuards,
  UseInterceptors,
} from '@nestjs/common';
import { RagGenerationService } from './services/rag-generation.service';
import { RateLimitGuard } from '@common/guards';
import { LoggingInterceptor } from '@common/interceptors';
import { CurrentUser } from '@common/decorators';

@Controller('api/rag')
@UseGuards(RateLimitGuard)
@UseInterceptors(LoggingInterceptor)
export class RAGController {
  constructor(
    private readonly generationService: RagGenerationService,
  ) {}

  /**
   * 基础对话接口 (Pure Chat)
   * 用于测试 LLM 连接，不涉及向量检索
   */
  @Post('chat')
  async chat(
    @Body() body: { message: string },
    @CurrentUser() user: any,
  ) {
    return this.generationService.chat(body.message);
  }

  // TODO: 后续恢复 ingest 和 query 接口，待 RAG 流程跑通后
}
