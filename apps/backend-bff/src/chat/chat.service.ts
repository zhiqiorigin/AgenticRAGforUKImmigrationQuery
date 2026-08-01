import { Injectable } from '@nestjs/common';
import { AuditLogService } from '../audit/audit-log.service';
import { CurrentUser } from '../auth/types/current-user.type';
import { CasesService } from '../cases/cases.service';
import { ConversationsService } from '../conversations/conversations.service';
import { TrafficMonitoringService } from '../monitoring/traffic-monitoring.service';
import { PythonAgentClient } from '../python/python-agent.client';
import { ChatResponseMapper } from './chat-response.mapper';
import { AgenticChatRequestDto } from './dto/chat-request.dto';
import { AgenticChatResponseDto } from './dto/chat-response.dto';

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
    this.monitoring.recordChatLifecycle('started');
    this.auditLog.record({
      userId: options.user?.id,
      action: 'chat.agentic.started',
      resourceType: 'conversation',
      resourceId: request.conversationId ?? request.conversation_id,
      result: 'success',
      metadata: {
        caseId: request.caseId,
        mode: 'agentic',
      },
    });
    const requestedConversationId = request.conversationId ?? request.conversation_id;
    this.conversationsService.assertCaseBinding(
      requestedConversationId,
      request.caseId,
      options.user?.id,
    );
    const pythonConversationId =
      this.conversationsService.resolvePythonConversationId(
        requestedConversationId,
        options.user?.id,
      );
    const knownFacts = this.resolveKnownFacts(request, options.user);
    try {
      const response = await this.pythonAgentClient.agentic(
        {
          question: request.question,
          top_k: request.top_k ?? 10,
          knowledge_base_id: request.knowledge_base_id,
          conversation_id: pythonConversationId,
          user_id: options.user?.id,
          category: request.category,
          known_facts: knownFacts,
          prior_intent: request.prior_intent,
        },
        { signal: options.signal },
      );
      const mapped = this.responseMapper.toAgenticResponse(response);
      const conversation = this.conversationsService.saveAgenticExchange({
        requestedConversationId,
        mode: 'agentic',
        request,
        response: mapped,
        userId: options.user?.id,
      });
      this.syncCaseFromResponse(request, mapped, options.user);

      this.monitoring.recordChatLifecycle('completed');
      this.auditLog.record({
        userId: options.user?.id,
        action: 'chat.agentic.completed',
        resourceType: 'conversation',
        resourceId: conversation.id,
        result: 'success',
        metadata: {
          caseId: request.caseId,
          citationCount: mapped.citations.length,
          retrievalCount: mapped.retrievalCount,
        },
      });
      return {
        ...mapped,
        conversationId: conversation.id,
      };
    } catch (error) {
      this.monitoring.recordChatLifecycle(this.toChatFailureStatus(error));
      this.auditLog.record({
        userId: options.user?.id,
        action: 'chat.agentic.failed',
        resourceType: 'conversation',
        resourceId: requestedConversationId,
        result: 'failure',
        metadata: {
          caseId: request.caseId,
          status: this.toChatFailureStatus(error),
        },
      });
      throw error;
    }
  }

  private resolveKnownFacts(
    request: AgenticChatRequestDto,
    user?: CurrentUser,
  ): Record<string, unknown> {
    if (!request.caseId || !user) {
      return request.known_facts ?? {};
    }

    const visaCase = this.casesService.getForUser(user.id, request.caseId);
    return {
      ...visaCase.knownFacts,
      ...(request.known_facts ?? {}),
    };
  }

  private syncCaseFromResponse(
    request: AgenticChatRequestDto,
    response: AgenticChatResponseDto,
    user?: CurrentUser,
  ): void {
    if (!request.caseId || !user) {
      return;
    }

    this.casesService.mergeAgentState(user.id, request.caseId, {
      knownFacts: response.agentState.extractedFacts,
      missingFacts: response.agentState.missingFacts,
    });
  }

  private toChatFailureStatus(error: unknown) {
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
