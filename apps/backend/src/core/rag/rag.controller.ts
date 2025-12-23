import {
  Controller,
  Post,
  Body,
  UseGuards,
  UseInterceptors,
  Logger,
} from '@nestjs/common';
import { RagGenerationService } from './services/rag-generation.service';
import { RagRetrievalService } from './services/rag-retrieval.service';
import { RateLimitGuard } from '@common/guards';
import { LoggingInterceptor } from '@common/interceptors';
import { CurrentUser } from '@common/decorators';
import { Inject } from '@nestjs/common';
import type { VectorizationService } from '../vectorization/interfaces/vectorization.interface';

@Controller('rag')
@UseGuards(RateLimitGuard)
@UseInterceptors(LoggingInterceptor)
export class RAGController {
  private readonly logger = new Logger(RAGController.name);

  constructor(
    private readonly generationService: RagGenerationService,
    private readonly retrievalService: RagRetrievalService,
    @Inject('VectorizationService')
    private readonly vectorizationService: VectorizationService,
  ) {}

  /**
   * 基础对话接口 (Pure Chat)
   * 用于测试 LLM 连接，不涉及向量检索
   */
  @Post('chat')
  async chat(
    @Body() body: { message: string; options?: any },
    @CurrentUser() user: any,
  ): Promise<any> {
    const response = await this.generationService.chat(body.message, body.options);
    return {
      success: true,
      response,
    };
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

    const document = {
      id: `doc_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
      content: body.text,
      metadata: {
        ...body.metadata,
        uploadedBy: user?.id || 'anonymous',
        timestamp: new Date().toISOString(),
      },
    };

    try {
      await this.vectorizationService.addDocuments([document]);

      return {
        success: true,
        message: 'Document ingested successfully',
        documentId: document.id,
      };
    } catch (error) {
      this.logger.error('Failed to ingest document', error);
      return {
        success: false,
        message: 'Failed to ingest document',
        error: error.message,
      };
    }
  }

  /**
   * RAG 问答接口 (Query)
   * 检索相关文档并生成回答
   */
  @Post('query')
  async query(
    @Body() body: {
      question: string;
      options?: {
        topK?: number;
        maxContextLength?: number;
        generationOptions?: any;
        advancedRetrieval?: boolean;
      };
    },
    @CurrentUser() user: any,
  ): Promise<any> {
    this.logger.log(`Querying: ${body.question}`);

    try {
      // 使用新的完整RAG流程
      const ragResult = await this.generationService.generateRAGAnswer(
        body.question,
        body.options || {}
      );

      return {
        success: true,
        question: body.question,
        answer: ragResult.answer,
        citations: ragResult.citations,
        usage: ragResult.usage,
        metadata: ragResult.metadata,
        retrieval: ragResult.retrieval,
      };
    } catch (error) {
      this.logger.error('RAG query failed', error);
      return {
        success: false,
        message: 'Failed to process query',
        error: error.message,
      };
    }
  }
}
