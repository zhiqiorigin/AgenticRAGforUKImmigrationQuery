import {
  Controller,
  Post,
  Get,
  Body,
  UseGuards,
  UseInterceptors,
} from '@nestjs/common';
import { RAGService } from './rag.service';
import { RateLimitGuard } from '../../common/guards';
import { LoggingInterceptor } from '../../common/interceptors';
import { RequestId } from '../../common/decorators';

@Controller('api/rag')
@UseGuards(RateLimitGuard)
@UseInterceptors(LoggingInterceptor)
export class RAGController {
  constructor(private readonly ragService: RAGService) {}

  @Post('index')
  async indexDocument(
    @Body() body: { content: string; metadata?: Record<string, any> },
    @RequestId() requestId: string,
  ) {
    return await this.ragService.indexDocument(body.content, body.metadata);
  }

  @Post('retrieve')
  async retrieve(
    @Body() body: { query: string; topK?: number },
    @RequestId() requestId: string,
  ) {
    return await this.ragService.retrieve(body.query, body.topK || 5);
  }

  @Post('context')
  async generateContext(
    @Body() body: { query: string },
    @RequestId() requestId: string,
  ) {
    return await this.ragService.generateContext(body.query);
  }

  @Post('clear')
  async clearIndex(@RequestId() requestId: string) {
    return await this.ragService.clearIndex();
  }
}
