import { BadGatewayException, Injectable } from '@nestjs/common';
import { randomUUID } from 'crypto';
import { AuditLogService } from '../audit/audit-log.service';
import { CurrentUser } from '../auth/types/current-user.type';
import { CasesService } from '../cases/cases.service';
import { ConversationsService } from '../conversations/conversations.service';
import { TrafficMonitoringService } from '../monitoring/traffic-monitoring.service';
import {
  PUBLIC_AGENT_EVENT_SCHEMA_VERSION,
  PublicAgentEvent,
  PublicErrorEvent,
  PublicRunStartedEvent,
} from '../python/dto/public-agent-event.dto';
import { PythonAgenticRequest } from '../python/dto/python-agentic-request.dto';
import { PythonAgentClient } from '../python/python-agent.client';
import { ChatResponseMapper } from './chat-response.mapper';
import { AgenticChatRequestDto } from './dto/chat-request.dto';
import { AgenticChatResponseDto } from './dto/chat-response.dto';
import { ChatStreamEventDto } from './dto/chat-stream-event.dto';

interface AgenticRequestContext {
  requestedConversationId?: string;
  pythonRequest: PythonAgenticRequest;
}

@Injectable()
export class ChatService {
  constructor(
    private readonly pythonAgentClient: PythonAgentClient,
    private readonly responseMapper: ChatResponseMapper,
    private readonly conversationsService: ConversationsService,
    private readonly monitoring: TrafficMonitoringService,
    private readonly casesService: CasesService,
    private readonly auditLog: AuditLogService,
  ) {}

  async agentic(
    request: AgenticChatRequestDto,
    options: { signal?: AbortSignal; user?: CurrentUser } = {},
  ): Promise<AgenticChatResponseDto> {
    const requestedConversationId =
      request.conversationId ?? request.conversation_id;
    this.recordStarted(request, options.user);
    try {
      const context = await this.prepareRequest(request, options.user);
      const response = await this.pythonAgentClient.agentic(
        context.pythonRequest,
        { signal: options.signal },
      );
      return await this.completeExchange({
        request,
        requestedConversationId: context.requestedConversationId,
        mapped: this.responseMapper.toAgenticResponse(response),
        user: options.user,
      });
    } catch (error) {
      this.recordFailed(request, requestedConversationId, error, options.user);
      throw error;
    }
  }

  async *streamAgentic(
    request: AgenticChatRequestDto,
    options: { signal?: AbortSignal; user?: CurrentUser } = {},
  ): AsyncGenerator<ChatStreamEventDto> {
    const requestedConversationId =
      request.conversationId ?? request.conversation_id;
    const fallbackRunId = randomUUID();
    let runId: string = fallbackRunId;
    let expectedSequence = 0;
    let runStarted = false;

    this.recordStarted(request, options.user);
    try {
      const context = await this.prepareRequest(request, options.user);
      const stream = this.pythonAgentClient.streamAgentic(
        context.pythonRequest,
        { signal: options.signal },
      );

      for await (const event of stream) {
        this.assertEventOrder(event, {
          runId: runStarted ? runId : undefined,
          expectedSequence,
          runStarted,
        });
        if (!runStarted) {
          runId = event.runId;
          runStarted = true;
        }
        expectedSequence += 1;

        if (event.type === 'final') {
          const response = await this.completeExchange({
            request,
            requestedConversationId: context.requestedConversationId,
            mapped: this.responseMapper.toAgenticResponse(event.response),
            user: options.user,
          });
          yield { ...event, response };
          return;
        }

        if (event.type === 'error') {
          this.recordFailed(
            request,
            requestedConversationId,
            event.error.code,
            options.user,
          );
          yield event;
          return;
        }

        yield event;
      }

      throw new BadGatewayException({
        code: 'upstream_error',
        message: 'Python Agent stream ended without a terminal event',
      });
    } catch (error) {
      this.recordFailed(request, requestedConversationId, error, options.user);
      if (!runStarted) {
        const started = this.createRunStarted(fallbackRunId);
        runId = fallbackRunId;
        expectedSequence = 1;
        yield started;
      }
      yield this.createStreamError(error, runId, expectedSequence);
    }
  }

  private async prepareRequest(
    request: AgenticChatRequestDto,
    user?: CurrentUser,
  ): Promise<AgenticRequestContext> {
    const requestedConversationId =
      request.conversationId ?? request.conversation_id;
    await this.conversationsService.assertCaseBinding(
      requestedConversationId,
      request.caseId,
      user?.id,
    );
    const pythonConversationId =
      await this.conversationsService.resolvePythonConversationId(
        requestedConversationId,
        user?.id,
      );
    return {
      requestedConversationId,
      pythonRequest: {
        question: request.question,
        knowledge_base_id: request.knowledge_base_id,
        conversation_id: pythonConversationId,
        user_id: user?.id,
        case_id: request.caseId,
        run_id: request.runId,
      },
    };
  }

  private async completeExchange(input: {
    request: AgenticChatRequestDto;
    requestedConversationId?: string;
    mapped: AgenticChatResponseDto;
    user?: CurrentUser;
  }): Promise<AgenticChatResponseDto> {
    const conversation = await this.conversationsService.saveAgenticExchange({
      requestedConversationId: input.requestedConversationId,
      mode: 'agentic',
      request: input.request,
      response: input.mapped,
      userId: input.user?.id,
    });
    await this.syncCaseFromResponse(input.request, input.mapped, input.user);
    this.monitoring.recordChatLifecycle('completed');
    this.auditLog.record({
      userId: input.user?.id,
      action: 'chat.agentic.completed',
      resourceType: 'conversation',
      resourceId: conversation.id,
      result: 'success',
      metadata: {
        caseId: input.request.caseId,
        citationCount: input.mapped.citations.length,
        retrievalCount: input.mapped.retrievalCount,
      },
    });
    return {
      ...input.mapped,
      conversationId: conversation.id,
    };
  }

  private recordStarted(
    request: AgenticChatRequestDto,
    user?: CurrentUser,
  ): void {
    this.monitoring.recordChatLifecycle('started');
    this.auditLog.record({
      userId: user?.id,
      action: 'chat.agentic.started',
      resourceType: 'conversation',
      resourceId: request.conversationId ?? request.conversation_id,
      result: 'success',
      metadata: {
        caseId: request.caseId,
        mode: 'agentic',
      },
    });
  }

  private recordFailed(
    request: AgenticChatRequestDto,
    requestedConversationId: string | undefined,
    error: unknown,
    user?: CurrentUser,
  ): void {
    const status = this.toChatFailureStatus(error);
    this.monitoring.recordChatLifecycle(status);
    this.auditLog.record({
      userId: user?.id,
      action: 'chat.agentic.failed',
      resourceType: 'conversation',
      resourceId: requestedConversationId,
      result: 'failure',
      metadata: {
        caseId: request.caseId,
        status,
      },
    });
  }

  private assertEventOrder(
    event: PublicAgentEvent,
    state: {
      runId?: string;
      expectedSequence: number;
      runStarted: boolean;
    },
  ): void {
    if (!state.runStarted && event.type !== 'run_started') {
      throw new BadGatewayException({
        code: 'upstream_error',
        message: 'Python Agent stream did not start with run_started',
      });
    }
    if (state.runId && event.runId !== state.runId) {
      throw new BadGatewayException({
        code: 'upstream_error',
        message: 'Python Agent stream changed runId',
      });
    }
    if (event.sequence !== state.expectedSequence) {
      throw new BadGatewayException({
        code: 'upstream_error',
        message: 'Python Agent stream sequence is invalid',
      });
    }
  }

  private createRunStarted(runId: string): PublicRunStartedEvent {
    return {
      schemaVersion: PUBLIC_AGENT_EVENT_SCHEMA_VERSION,
      runId,
      sequence: 0,
      timestamp: new Date().toISOString(),
      type: 'run_started',
      label: 'Working on your question',
    };
  }

  private createStreamError(
    error: unknown,
    runId: string,
    sequence: number,
  ): PublicErrorEvent {
    const failureStatus = this.toChatFailureStatus(error);
    const code =
      failureStatus === 'timeout'
        ? 'timeout'
        : failureStatus === 'cancelled'
          ? 'cancelled'
          : failureStatus === 'upstream_error'
            ? 'upstream_error'
            : 'internal_error';
    return {
      schemaVersion: PUBLIC_AGENT_EVENT_SCHEMA_VERSION,
      runId,
      sequence,
      timestamp: new Date().toISOString(),
      type: 'error',
      error: {
        status:
          code === 'timeout'
            ? 'timed_out'
            : code === 'cancelled'
              ? 'cancelled'
              : 'failed',
        code,
        message:
          code === 'timeout'
            ? 'The assistant took too long to respond.'
            : code === 'cancelled'
              ? 'The request was cancelled.'
              : 'The assistant could not complete this request.',
        retryable: code !== 'internal_error',
      },
    };
  }

  private async syncCaseFromResponse(
    request: AgenticChatRequestDto,
    response: AgenticChatResponseDto,
    user?: CurrentUser,
  ): Promise<void> {
    if (!request.caseId || !user) {
      return;
    }

    await this.casesService.mergeAgentState(user.id, request.caseId, {
      knownFacts: response.agentState.extractedFacts,
      missingFacts: response.agentState.missingFacts,
    });
  }

  private toChatFailureStatus(error: unknown) {
    if (typeof error === 'string') {
      if (
        error === 'timeout' ||
        error === 'cancelled' ||
        error === 'upstream_error'
      ) {
        return error;
      }
      return 'failed';
    }
    const response =
      typeof (error as { getResponse?: () => unknown })?.getResponse ===
      'function'
        ? (error as { getResponse: () => unknown }).getResponse()
        : undefined;
    const code =
      response && typeof response === 'object' && 'code' in response
        ? String((response as { code: unknown }).code)
        : undefined;

    if (code === 'timeout') {
      return 'timeout';
    }
    if (code === 'cancelled') {
      return 'cancelled';
    }
    if (code === 'upstream_error') {
      return 'upstream_error';
    }
    return 'failed';
  }
}
