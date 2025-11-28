import {
  Controller,
  Post,
  Body,
  UseGuards,
  UseInterceptors,
  Logger,
} from '@nestjs/common';
import { RagGenerationService } from './services/rag-generation.service';
import { RagVectorService } from './services/rag-vector.service';
import { RateLimitGuard } from '@common/guards';
import { LoggingInterceptor } from '@common/interceptors';
import { CurrentUser } from '@common/decorators';
import { Document } from '@langchain/core/documents';

@Controller('api/rag')
@UseGuards(RateLimitGuard)
@UseInterceptors(LoggingInterceptor)
export class RAGController {
  private readonly logger = new Logger(RAGController.name);

  constructor(
    private readonly generationService: RagGenerationService,
    private readonly vectorService: RagVectorService,
  ) {}

  /**
   * 基础对话接口 (Pure Chat)
   * 用于测试 LLM 连接，不涉及向量检索
   */
  @Post('chat')
  async chat(
    @Body() body: { message: string },
    @CurrentUser() user: any,
  ): Promise<any> {
    return this.generationService.chat(body.message);
  }

  /**
   * 文档上传接口 (Ingest)
   * 将文本转换为向量并存入数据库
   */
  @Post('ingest')
  async ingest(
    @Body() body: { text: string; metadata?: any },
    @CurrentUser() user: any,
  ): Promise<any> {
    this.logger.log(`Ingesting text: ${body.text.substring(0, 20)}...`);
    
    const doc = new Document({
      pageContent: body.text,
      metadata: {
        ...body.metadata,
        uploadedBy: user?.id || 'anonymous',
        timestamp: new Date().toISOString(),
      },
    });

    await this.vectorService.addDocuments([doc]);
    
    return {
      success: true,
      message: 'Document ingested successfully',
    };
  }

  /**
   * RAG 问答接口 (Query)
   * 检索相关文档并生成回答
   */
  @Post('query')
  async query(
    @Body() body: { question: string },
    @CurrentUser() user: any,
  ): Promise<any> {
    this.logger.log(`Querying: ${body.question}`);

    // 1. 检索 (Retrieve)
    const vectorStore = await this.vectorService.getVectorStore();
    const results = await vectorStore.similaritySearch(body.question, 3); // Top 3

    this.logger.log(`Retrieved ${results.length} documents`);

    // 2. 生成 (Generate)
    const answer = await this.generationService.generateAnswer(
      body.question,
      results
    );

    return answer;
  }
}
