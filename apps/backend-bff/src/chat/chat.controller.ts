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
import type { Response } from 'express';
import type { Request } from 'express';
import { CurrentUserContext } from '../auth/decorators/current-user.decorator';
import type { CurrentUser } from '../auth/types/current-user.type';
import { TrafficMonitoringService } from '../monitoring/traffic-monitoring.service';
import { ChatService } from './chat.service';
import { AgenticChatRequestDto } from './dto/chat-request.dto';
import { AgenticChatResponseDto } from './dto/chat-response.dto';
import { ChatStreamEventDto } from './dto/chat-stream-event.dto';

@Controller('chat')
export class ChatController {
  private readonly logger = new Logger(ChatController.name);
  private readonly heartbeatIntervalMs = 10_000;

  constructor(
    private readonly chatService: ChatService,
    private readonly monitoring: TrafficMonitoringService,
  ) {}

  @Post('agentic')
  @HttpCode(HttpStatus.OK)
  agentic(
    @Body() body: AgenticChatRequestDto,
    @CurrentUserContext() user: CurrentUser,
    @Req() request?: Request & { requestId?: string },
  ): Promise<AgenticChatResponseDto> {
    return this.chatService.agentic(body, {
      user,
      requestId: request?.requestId,
      traceparent: request?.header('traceparent'),
      tracestate: request?.header('tracestate'),
    });
  }

  @Post('agentic/stream')
  async streamAgentic(
    @Body() body: AgenticChatRequestDto,
    @CurrentUserContext() user: CurrentUser,
    @Res() response: Response,
    @Req() request?: Request & { requestId?: string },
  ): Promise<void> {
    let clientDisconnected = false;

    response.on('close', () => {
      clientDisconnected = true;
      this.monitoring.recordChatLifecycle('client_disconnect');
      // Keep consuming the upstream run. The reconnecting client uses the same
      // runId and receives Redis-backed replay instead of starting it again.
    });

    this.prepareSse(response);
    const heartbeat = setInterval(() => {
      if (!clientDisconnected && !response.writableEnded) {
        response.write(': heartbeat\n\n');
        (response as Response & { flush?: () => void }).flush?.();
      }
    }, this.heartbeatIntervalMs);

    try {
      for await (const event of this.chatService.streamAgentic(body, {
        user,
        requestId: request?.requestId,
        traceparent: request?.header('traceparent'),
        tracestate: request?.header('tracestate'),
      })) {
        if (clientDisconnected) {
          if (event.type === 'final' || event.type === 'error') {
            break;
          }
          continue;
        }
        this.writeEvent(response, event);
      }
    } catch (error) {
      this.logger.warn(
        `Chat stream relay failed: ${
          error instanceof Error ? error.message : String(error)
        }`,
      );
    } finally {
      clearInterval(heartbeat);

      if (!response.writableEnded) {
        response.end();
      }
    }
  }

  private prepareSse(response: Response): void {
    response.status(HttpStatus.OK);
    response.setHeader('content-type', 'text/event-stream; charset=utf-8');
    response.setHeader('cache-control', 'no-cache, no-transform');
    response.setHeader('connection', 'keep-alive');
    response.setHeader('x-accel-buffering', 'no');
    response.flushHeaders?.();
    response.write(': connected\n\n');
    (response as Response & { flush?: () => void }).flush?.();
  }

  private writeEvent(response: Response, event: ChatStreamEventDto): void {
    const browserEvent =
      event.type === 'answer_delta' || event.type === 'thinking.delta'
        ? (() => {
            const { timestamp: _timestamp, ...compactEvent } = event;
            return compactEvent;
          })()
        : event;
    response.write(`id: ${event.sequence}\ndata: ${JSON.stringify(browserEvent)}\n\n`);
    (response as Response & { flush?: () => void }).flush?.();
  }
}
