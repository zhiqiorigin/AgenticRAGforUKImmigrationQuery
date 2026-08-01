import {
  Body,
  Controller,
  HttpCode,
  HttpStatus,
  Logger,
  Post,
  Req,
  Res,
} from '@nestjs/common';
import type { Request, Response } from 'express';
import { TrafficMonitoringService } from '../monitoring/traffic-monitoring.service';
import { ChatService } from './chat.service';
import { AgenticChatRequestDto } from './dto/chat-request.dto';
import { AgenticChatResponseDto } from './dto/chat-response.dto';
import {
  ChatStreamErrorEventDto,
  ChatStreamEventDto,
} from './dto/chat-stream-event.dto';
import { CurrentUserContext } from '../auth/decorators/current-user.decorator';
import type { CurrentUser } from '../auth/types/current-user.type';

@Controller('chat')
export class ChatController {
  private readonly logger = new Logger(ChatController.name);

  constructor(
    private readonly chatService: ChatService,
    private readonly monitoring: TrafficMonitoringService,
  ) {}

  @Post('agentic')
  @HttpCode(HttpStatus.OK)
  agentic(
    @Body() body: AgenticChatRequestDto,
    @CurrentUserContext() user: CurrentUser,
  ): Promise<AgenticChatResponseDto> {
    return this.chatService.agentic(body, { user });
  }

  @Post('agentic/stream')
  async streamAgentic(
    @Body() body: AgenticChatRequestDto,
    @CurrentUserContext() user: CurrentUser,
    @Req() request: Request,
    @Res() response: Response,
  ): Promise<void> {
    const controller = new AbortController();
    let clientDisconnected = false;
    let completed = false;

    request.on('close', () => {
      if (!completed) {
        clientDisconnected = true;
        this.monitoring.recordChatLifecycle('client_disconnect');
        controller.abort();
      }
    });

    this.prepareSse(response);
    this.writeEvent(response, {
      type: 'progress',
      stage: 'queued',
      label: 'Request accepted',
    });

    try {
      this.writeEvent(response, {
        type: 'progress',
        stage: 'understanding_question',
        label: 'Understanding the question',
      });
      this.writeEvent(response, {
        type: 'progress',
        stage: 'retrieving_evidence',
        label: 'Retrieving GOV.UK evidence',
      });

      const result = await this.chatService.agentic(body, {
        user,
        signal: controller.signal,
      });

      if (clientDisconnected) {
        return;
      }

      this.writeEvent(response, {
        type: 'progress',
        stage: 'reviewing_evidence',
        label: 'Reviewing evidence',
      });
      this.writeEvent(response, {
        type: 'progress',
        stage: 'generating_answer',
        label: 'Generating answer',
      });

      for (const delta of this.chunkAnswer(result.answer)) {
        if (clientDisconnected) {
          return;
        }
        this.writeEvent(response, { type: 'message_delta', delta });
      }

      this.writeEvent(response, {
        type: 'progress',
        stage: 'checking_answer',
        label: 'Checking answer',
      });
      this.writeEvent(response, {
        type: 'progress',
        stage: 'preparing_citations',
        label: 'Preparing citations',
      });
      this.writeEvent(response, { type: 'final', response: result });
      this.writeEvent(response, {
        type: 'progress',
        stage: 'completed',
        label: 'Completed',
      });
      this.writeEvent(response, { type: 'done' });
    } catch (error) {
      if (!clientDisconnected) {
        this.writeEvent(response, this.toStreamError(error));
        this.writeEvent(response, { type: 'done' });
      }
    } finally {
      completed = true;
      response.end();
    }
  }

  private prepareSse(response: Response): void {
    response.status(HttpStatus.OK);
    response.setHeader('content-type', 'text/event-stream; charset=utf-8');
    response.setHeader('cache-control', 'no-cache, no-transform');
    response.setHeader('connection', 'keep-alive');
    response.flushHeaders?.();
  }

  private writeEvent(response: Response, event: ChatStreamEventDto): void {
    response.write(`data: ${JSON.stringify(event)}\n\n`);
  }

  private chunkAnswer(answer: string): string[] {
    const chunkSize = 80;
    const chunks: string[] = [];
    for (let index = 0; index < answer.length; index += chunkSize) {
      chunks.push(answer.slice(index, index + chunkSize));
    }
    return chunks.length ? chunks : [''];
  }

  private toStreamError(error: unknown): ChatStreamErrorEventDto {
    const statusCode =
      typeof (error as { getStatus?: () => number })?.getStatus === 'function'
        ? (error as { getStatus: () => number }).getStatus()
        : undefined;
    const response =
      typeof (error as { getResponse?: () => unknown })?.getResponse ===
      'function'
        ? (error as { getResponse: () => unknown }).getResponse()
        : undefined;
    const responseCode =
      response && typeof response === 'object' && 'code' in response
        ? String((response as { code: unknown }).code)
        : undefined;

    const code =
      responseCode === 'timeout' ||
      responseCode === 'cancelled' ||
      responseCode === 'upstream_error'
        ? responseCode
        : statusCode === HttpStatus.GATEWAY_TIMEOUT
          ? 'timeout'
          : 'internal_error';

    const message =
      response && typeof response === 'object' && 'message' in response
        ? String((response as { message: unknown }).message)
        : error instanceof Error
          ? error.message
          : 'Chat stream failed';

    this.logger.warn(`Chat stream failed: ${message}`);

    return {
      type: 'error',
      error: {
        code,
        message,
        statusCode,
      },
    };
  }
}
