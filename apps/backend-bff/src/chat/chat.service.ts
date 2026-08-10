import {
  BadGatewayException,
  BadRequestException,
  Injectable,
  Optional,
} from '@nestjs/common';
import { randomUUID } from 'crypto';
import { AuditLogService } from '../audit/audit-log.service';
import { CurrentUser } from '../auth/types/current-user.type';
import { CasesService } from '../cases/cases.service';
import {
  ApplicationProposalsService,
  TrustedApplicationSnapshot,
} from '../cases/application-proposals.service';
import { ConversationsService } from '../conversations/conversations.service';
import { TrafficMonitoringService } from '../monitoring/traffic-monitoring.service';
import { ObservabilityService } from '../monitoring/observability.service';
import {
  PUBLIC_AGENT_EVENT_SCHEMA_VERSION,
  PublicAgentEvent,
  PublicErrorEvent,
  PublicRunStartedEvent,
} from '../python/dto/public-agent-event.dto';
import { PythonAgenticRequest } from '../python/dto/python-agentic-request.dto';
import { PythonAgentClient } from '../python/python-agent.client';
import { ChatResponseMapper } from './chat-response.mapper';
import { ChatImagesService } from './chat-images.service';
import {
  AgenticChatRequestDto,
  ChatImageAttachmentDto,
} from './dto/chat-request.dto';
import { AgenticChatResponseDto } from './dto/chat-response.dto';
import { ChatStreamEventDto } from './dto/chat-stream-event.dto';

interface AgenticRequestContext {
  requestedConversationId?: string;
  pythonRequest: PythonAgenticRequest;
  runId: string;
  trustedSnapshots: Record<string, TrustedApplicationSnapshot>;
  storedAttachments: ChatImageAttachmentDto[];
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
    private readonly chatImagesService: ChatImagesService,
    @Optional()
    private readonly applicationProposals?: ApplicationProposalsService,
    @Optional()
    private readonly observability?: ObservabilityService,
  ) {}

  async agentic(
    request: AgenticChatRequestDto,
    options: {
      signal?: AbortSignal;
      user?: CurrentUser;
      requestId?: string;
      traceparent?: string;
      tracestate?: string;
    } = {},
  ): Promise<AgenticChatResponseDto> {
    const requestedConversationId =
      request.conversationId ?? request.conversation_id;
    let activeRunId = request.runId;
    this.recordStarted(request, options.user);
    try {
      const context = await this.prepareRequest(request, options.user);
      activeRunId = context.runId;
      this.observability?.startRun({
        runId: context.runId,
        requestId: options.requestId,
        userId: options.user?.id,
        conversationId: context.requestedConversationId,
      });
      const response = await this.pythonAgentClient.agentic(
        context.pythonRequest,
        {
          signal: options.signal,
          requestId: options.requestId,
          runId: context.runId,
          traceparent: options.traceparent,
          tracestate: options.tracestate,
        },
      );
      return await this.completeExchange({
        request,
        requestedConversationId: context.requestedConversationId,
        mapped: this.responseMapper.toAgenticResponse(response),
        context,
        user: options.user,
      });
    } catch (error) {
      if (activeRunId)
        this.observability?.completeRun({
          runId: activeRunId,
          status: this.toChatFailureStatus(error),
          errorCode: this.toChatFailureStatus(error),
        });
      this.recordFailed(request, requestedConversationId, error, options.user);
      throw error;
    }
  }

  async *streamAgentic(
    request: AgenticChatRequestDto,
    options: {
      signal?: AbortSignal;
      user?: CurrentUser;
      requestId?: string;
      traceparent?: string;
      tracestate?: string;
    } = {},
  ): AsyncGenerator<ChatStreamEventDto> {
    const requestedConversationId =
      request.conversationId ?? request.conversation_id;
    const fallbackRunId = randomUUID();
    const afterSequence = request.afterSequence ?? -1;
    const isResume = afterSequence >= 0;
    if (isResume && !request.runId) {
      throw new BadRequestException({
        code: 'invalid_stream_cursor',
        message: 'afterSequence requires the runId of the stream being resumed.',
      });
    }
    let runId: string = isResume && request.runId ? request.runId : fallbackRunId;
    let expectedSequence = afterSequence + 1;
    // A resumed subscription intentionally begins at the next unseen event,
    // rather than replaying run_started from sequence zero.
    let runStarted = isResume;

    this.recordStarted(request, options.user);
    try {
      const context = await this.prepareRequest(request, options.user);
      this.observability?.startRun({
        runId: context.runId,
        requestId: options.requestId,
        userId: options.user?.id,
        conversationId: context.requestedConversationId,
      });
      const stream = this.pythonAgentClient.streamAgentic(
        context.pythonRequest,
        {
          signal: options.signal,
          requestId: options.requestId,
          runId: context.runId,
          traceparent: options.traceparent,
          tracestate: options.tracestate,
        },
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
          if (options.signal?.aborted) {
            return;
          }
          const response = await this.completeExchange({
            request,
            requestedConversationId: context.requestedConversationId,
            mapped: this.responseMapper.toAgenticResponse(event.response),
            context,
            user: options.user,
          });
          yield { ...event, response };
          return;
        }

        if (event.type === 'error') {
          this.observability?.completeRun({
            runId,
            status: this.toChatFailureStatus(event.error.code),
            errorCode: event.error.code,
          });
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
      this.observability?.completeRun({
        runId,
        status: this.toChatFailureStatus(error),
        errorCode: this.toChatFailureStatus(error),
      });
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
    const boundCaseId = await this.conversationsService.getCaseBinding(
      requestedConversationId,
      user?.id,
    );
    const applicationRuntime = user
      ? await this.casesService.buildAgentRuntimeBundle(user.id, {
          boundCaseId,
          activeCaseId: request.caseId,
        })
      : { publicBundle: {}, trustedSnapshots: {} };
    const runId = request.runId ?? randomUUID();
    const inlineAttachments = this.validateAttachments(
      request.attachments ?? [],
    );
    const resolvedAttachments = await this.resolveAttachmentIds(
      request.attachmentIds ?? [],
      user?.id,
    );
    const allAttachments = [...inlineAttachments, ...resolvedAttachments];
    return {
      requestedConversationId,
      runId,
      trustedSnapshots: applicationRuntime.trustedSnapshots,
      storedAttachments: [
        ...resolvedAttachments.map(({ dataUrl: _dataUrl, ...attachment }) => ({
          ...attachment,
          dataUrl: '',
        })),
        ...(request.attachments ?? []).map((attachment) => ({
          ...attachment,
          dataUrl: '',
        })),
      ],
      pythonRequest: {
        question: request.question,
        knowledge_base_id: request.knowledge_base_id,
        conversation_id: pythonConversationId,
        user_id: user?.id,
        run_id: runId,
        application_context: applicationRuntime.publicBundle,
        image_attachments: allAttachments.map((attachment) => ({
          id: attachment.id,
          name: attachment.name,
          media_type: attachment.mediaType,
          data_url: attachment.dataUrl,
          size: attachment.size,
          width: attachment.width,
          height: attachment.height,
        })),
        ...(request.afterSequence === undefined
          ? {}
          : { after_sequence: request.afterSequence }),
      },
    };
  }

  async saveCancelledStreamExchange(
    request: AgenticChatRequestDto,
    user?: CurrentUser,
    partialText?: string,
  ): Promise<void> {
    const storedAttachments = await this.buildStoredAttachments(
      request.attachmentIds ?? [],
      request.attachments ?? [],
      user?.id,
    );
    await this.conversationsService.saveCancelledExchange({
      requestedConversationId:
        request.conversationId ?? request.conversation_id,
      mode: 'agentic',
      request: {
        ...request,
        attachments: storedAttachments,
      },
      userId: user?.id,
      partialText: partialText ?? '',
    });
  }

  private validateAttachments(
    attachments: ChatImageAttachmentDto[],
  ): ChatImageAttachmentDto[] {
    const maxTotalBytes = 8 * 1024 * 1024;
    let totalBytes = 0;
    for (const attachment of attachments) {
      const expectedPrefix = `data:${attachment.mediaType};base64,`;
      if (!attachment.dataUrl.startsWith(expectedPrefix)) {
        throw new BadRequestException({
          code: 'invalid_image_attachment',
          message: 'An attached image has an invalid media type.',
        });
      }
      const encoded = attachment.dataUrl.slice(expectedPrefix.length);
      if (!encoded || !/^[A-Za-z0-9+/]+={0,2}$/.test(encoded)) {
        throw new BadRequestException({
          code: 'invalid_image_attachment',
          message: 'An attached image is not valid base64 data.',
        });
      }
      const decoded = Buffer.from(encoded, 'base64');
      const decodedBytes = decoded.byteLength;
      if (decodedBytes !== attachment.size || decodedBytes > 4 * 1024 * 1024) {
        throw new BadRequestException({
          code: 'invalid_image_attachment',
          message: 'An attached image exceeds the allowed size.',
        });
      }
      if (!this.matchesImageSignature(decoded, attachment.mediaType)) {
        throw new BadRequestException({
          code: 'invalid_image_attachment',
          message: 'An attached file does not match its declared image type.',
        });
      }
      totalBytes += decodedBytes;
    }
    if (totalBytes > maxTotalBytes) {
      throw new BadRequestException({
        code: 'image_attachments_too_large',
        message: 'Attached images may use up to 8 MB per message.',
      });
    }
    return attachments;
  }

  /**
   * Resolve attachmentIds into ChatImageAttachmentDto with base64 data_url.
   * Reads the stored file from disk, base64-encodes it, and returns the
   * same shape as an inline attachment so Python requires zero changes.
   */
  private async resolveAttachmentIds(
    ids: string[],
    userId?: string,
  ): Promise<ChatImageAttachmentDto[]> {
    if (!ids.length) return [];
    if (!userId) {
      throw new BadRequestException(
        'An authenticated user is required for image attachments.',
      );
    }

    const results = await Promise.all(
      ids.map(async (fileId) => {
        const { image, buffer } = await this.chatImagesService.loadForAgent(
          fileId,
          userId,
        );
        const dataUrl = `data:${image.mimeType};base64,${buffer.toString('base64')}`;
        return {
          id: fileId,
          name: image.originalName,
          mediaType: image.mimeType as ChatImageAttachmentDto['mediaType'],
          dataUrl,
          size: buffer.byteLength,
          width: image.width ?? undefined,
          height: image.height ?? undefined,
        };
      }),
    );

    // Enforce total size limit (same as inline attachments)
    const maxTotalBytes = 8 * 1024 * 1024;
    const totalBytes = results.reduce((sum, a) => sum + a.size, 0);
    if (totalBytes > maxTotalBytes) {
      throw new BadRequestException({
        code: 'image_attachments_too_large',
        message: 'Attached images may use up to 8 MB per message.',
      });
    }

    return results;
  }

  /**
   * Convert attachmentIds + legacy inline attachments into the stored
   * reference format (without base64 dataUrl) for DB persistence.
   */
  private async buildStoredAttachments(
    ids: string[],
    inlineAttachments: ChatImageAttachmentDto[],
    userId?: string,
  ): Promise<ChatImageAttachmentDto[]> {
    if (ids.length && !userId) {
      throw new BadRequestException(
        'An authenticated user is required for image attachments.',
      );
    }
    // Resolve fileIds to stored references
    const resolvedRefs = await Promise.all(
      ids.map(async (fileId) => {
        const { image: record } = await this.chatImagesService.loadForAgent(
          fileId,
          userId!,
        );
        return {
          id: fileId,
          name: record.originalName,
          mediaType: record.mimeType as ChatImageAttachmentDto['mediaType'],
          dataUrl: '', // placeholder — stored format never includes data
          size: record.size,
          width: record.width ?? undefined,
          height: record.height ?? undefined,
        };
      }),
    );
    // Legacy inline attachments: strip dataUrl to avoid storing base64 in DB
    const strippedInlines = inlineAttachments.map((a) => ({
      ...a,
      dataUrl: '', // stored without base64
    }));
    return [...resolvedRefs, ...strippedInlines];
  }

  private matchesImageSignature(
    value: Buffer,
    mediaType: ChatImageAttachmentDto['mediaType'],
  ): boolean {
    if (mediaType === 'image/png') {
      return value
        .subarray(0, 8)
        .equals(Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]));
    }
    if (mediaType === 'image/jpeg') {
      return (
        value.length >= 3 &&
        value[0] === 0xff &&
        value[1] === 0xd8 &&
        value[2] === 0xff
      );
    }
    return (
      value.length >= 12 &&
      value.subarray(0, 4).toString('ascii') === 'RIFF' &&
      value.subarray(8, 12).toString('ascii') === 'WEBP'
    );
  }

  private async completeExchange(input: {
    request: AgenticChatRequestDto;
    requestedConversationId?: string;
    mapped: AgenticChatResponseDto;
    context: AgenticRequestContext;
    user?: CurrentUser;
  }): Promise<AgenticChatResponseDto> {
    const selectedRef = input.mapped.selectedApplicationCaseRef ?? undefined;
    const selectedSnapshot = selectedRef
      ? input.context.trustedSnapshots[selectedRef]
      : undefined;
    const { applicationProposalDraft, privateObservability, ...publicMapped } =
      input.mapped;
    let response: AgenticChatResponseDto = {
      ...publicMapped,
      runId: input.context.runId,
      applicationProposal: null,
    };
    const conversation = await this.conversationsService.saveAgenticExchange({
      requestedConversationId: input.requestedConversationId,
      mode: 'agentic',
      request: {
        ...input.request,
        caseId: selectedSnapshot?.caseId ?? input.request.caseId,
        runId: input.context.runId,
        attachments: input.context.storedAttachments,
      },
      response,
      userId: input.user?.id,
    });
    if (selectedSnapshot) {
      await this.conversationsService.bindCaseOnce(
        conversation.id,
        selectedSnapshot.caseId,
        input.user?.id,
      );
    }
    if (applicationProposalDraft && input.user && this.applicationProposals) {
      try {
        const proposal = await this.applicationProposals.persistAgentDraft({
          userId: input.user.id,
          conversationId: conversation.id,
          sourceMessageId: input.context.runId,
          runId: input.context.runId,
          draft: applicationProposalDraft as never,
          snapshots: input.context.trustedSnapshots,
        });
        response = {
          ...response,
          applicationProposal: proposal,
        };
      } catch (error) {
        const unavailable = this.proposalUnavailable(error);
        response = {
          ...response,
          applicationProposal: null,
          applicationProposalUnavailable: unavailable,
          answer: `${response.answer}\n\nNo suggestion was saved: ${unavailable.message}`,
        };
      }
      await this.conversationsService.updateLatestAssistantResponse(
        conversation.id,
        response,
      );
    }
    this.monitoring.recordChatLifecycle('completed');
    this.observability?.completeRun({
      runId: input.context.runId,
      status: 'completed',
      summary: this.toUsageSummary({ ...input.mapped, privateObservability }),
    });
    this.auditLog.record({
      userId: input.user?.id,
      action: 'chat.agentic.completed',
      resourceType: 'conversation',
      resourceId: conversation.id,
      result: 'success',
      metadata: {
        caseId: input.request.caseId,
        citationCount: response.citations.length,
        retrievalCount: response.retrievalCount,
      },
    });
    return {
      ...response,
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
        attachmentCount:
          request.attachmentIds?.length ?? request.attachments?.length ?? 0,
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

  private proposalUnavailable(error: unknown) {
    const payload =
      typeof (error as { getResponse?: () => unknown })?.getResponse ===
      'function'
        ? (error as { getResponse: () => unknown }).getResponse()
        : undefined;
    if (payload && typeof payload === 'object') {
      const value = payload as Record<string, unknown>;
      return {
        code:
          typeof value.code === 'string' ? value.code : 'proposal_unavailable',
        message:
          typeof value.message === 'string'
            ? value.message
            : 'The application changed before the suggestion could be saved.',
      };
    }
    return {
      code: 'proposal_unavailable',
      message: 'The suggestion could not be saved. No changes were made.',
    };
  }

  private toUsageSummary(response: AgenticChatResponseDto) {
    const usage = response.agentState.tokenUsage ?? {};
    const trace = (
      response as AgenticChatResponseDto & {
        privateObservability?: Record<string, unknown>;
      }
    ).privateObservability;
    const calls = Array.isArray(trace?.modelCalls)
      ? (trace.modelCalls as never[])
      : [];
    return {
      handler: typeof trace?.handler === 'string' ? trace.handler : undefined,
      route: typeof trace?.route === 'string' ? trace.route : undefined,
      durationMs:
        typeof trace?.durationMs === 'number' ? trace.durationMs : undefined,
      verified: trace?.usageVerified === true,
      calls: calls.length
        ? calls
        : [
            {
              callId: `${response.runId ?? 'run'}-aggregate`,
              provider: 'unknown',
              model: 'unknown',
              operation: 'agent_run',
              inputTokens: usage.input_tokens ?? usage.inputTokens ?? 0,
              outputTokens: usage.output_tokens ?? usage.outputTokens ?? 0,
              totalTokens: usage.total_tokens ?? usage.totalTokens ?? 0,
            },
          ],
    };
  }
}
