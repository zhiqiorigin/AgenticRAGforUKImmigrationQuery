import {
  Controller,
  Post,
  Body,
  UseGuards,
  UseInterceptors,
  Logger,
  BadRequestException,
} from '@nestjs/common';
import { RagGenerationService } from './services/rag-generation.service';
import { RateLimitGuard } from '@common/guards';
import { LoggingInterceptor } from '@common/interceptors';
import { CurrentUser } from '@common/decorators';
import { KnowledgeBaseService } from '../../features/knowledgeBase/knowledgeBase.service';
import { RagQueryDto } from './dto/rag-query.dto';

@Controller('rag')
@UseGuards(RateLimitGuard)
@UseInterceptors(LoggingInterceptor)
export class RAGController {
  private readonly logger = new Logger(RAGController.name);

  constructor(
    private readonly generationService: RagGenerationService,
    private readonly knowledgeBaseService: KnowledgeBaseService,
  ) {}

  /**
   * RAG 问答接口 (Query)
   * 检索相关文档并生成回答
   */
  @Post('query')
  async query(@Body() dto: RagQueryDto, @CurrentUser() user: any) {
    this.logger.log(`Querying: ${dto.question}`);

    try {
      // 确定使用的向量库名称和嵌入模型配置
      let collectionName = dto.vectorNamespace;
      let embeddingConfig;

      // 如果指定了 knowledgeBaseId，则查询 KB 信息
      if (dto.knowledgeBaseId) {
        try {
          const kb = await this.knowledgeBaseService.findOne(dto.knowledgeBaseId);
          // 如果没有直接指定 vectorNamespace，则使用 KB 的
          if (!collectionName) {
            collectionName = kb.vectorNamespace;
          }
          // 获取嵌入模型配置
          embeddingConfig = kb.embeddingConfig;
        } catch (error) {
          this.logger.warn(`Knowledge base not found: ${dto.knowledgeBaseId}`);
          if (!collectionName) {
             throw new BadRequestException(`Invalid knowledgeBaseId: ${dto.knowledgeBaseId}`);
          }
        }
      }

      // 如果两者都没传，默认使用 documents
      if (!collectionName) {
        collectionName = 'documents';
        this.logger.warn('No vectorNamespace or knowledgeBaseId provided, using default "documents"');
      }

      this.logger.log(`Using vector collection: ${collectionName}`);
      if (embeddingConfig) {
        this.logger.log(`Using embedding config: ${JSON.stringify(embeddingConfig)}`);
      }

      // 使用新的完整RAG流程
      const ragResult = await this.generationService.generateRAGAnswer(
        dto.question,
        {
          ...(dto.options || {}),
          collectionName, 
          embeddingConfig,
        }
      );

      return {
        question: dto.question,
        answer: ragResult.answer,
        citations: ragResult.citations, // 这里包含了信息源
        usage: ragResult.usage,
        metadata: ragResult.metadata,
        retrieval: ragResult.retrieval,
      };
    } catch (error) {
      this.logger.error('RAG query failed', error);
      throw error;
    }
  }
}
