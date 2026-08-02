import { Injectable } from '@nestjs/common';
import {
  PythonAgenticResponse,
  PythonAgentState,
  PythonCitation,
} from '../python/dto/python-agentic-response.dto';
import {
  AgenticChatResponseDto,
  ChatCitationDto,
  PublicAgentStateDto,
} from './dto/chat-response.dto';

@Injectable()
export class ChatResponseMapper {
  toAgenticResponse(payload: PythonAgenticResponse): AgenticChatResponseDto {
    return {
      question: String(payload.question ?? ''),
      answer: String(payload.answer ?? ''),
      citations: (payload.citations ?? []).map((citation, index) =>
        this.toCitation(citation, index),
      ),
      retrievalCount: Number(payload.retrieval_count ?? 0),
      conversationId: payload.conversation_id ?? null,
      agentState: this.toPublicAgentState(payload.agent_state ?? {}),
      applicationProposalDraft: payload.application_proposal_draft ?? null,
      selectedApplicationCaseRef:
        payload.selected_application_case_ref ?? null,
      applicationTaskMode: payload.application_task_mode ?? null,
      applicationCaseSelection: payload.application_case_selection ?? null,
      privateObservability: payload.private_observability ?? null,
    };
  }

  private toCitation(citation: PythonCitation, index: number): ChatCitationDto {
    const sourceId = String(citation.source_id ?? `citation-${index + 1}`);

    return {
      id: sourceId,
      sourceId,
      title: String(citation.title ?? 'GOV.UK source'),
      url: String(citation.url ?? ''),
      category: citation.category ?? null,
      sectionTitle: citation.section_title ?? null,
      snippet: String(citation.snippet ?? ''),
      score:
        typeof citation.score === 'number' && Number.isFinite(citation.score)
          ? citation.score
          : undefined,
    };
  }

  private toPublicAgentState(state: PythonAgentState): PublicAgentStateDto {
    return {
      mode: this.stringOrNull(state.mode) ?? undefined,
      needsClarification: Boolean(state.needs_clarification),
      intent: this.stringOrNull(state.intent),
      selectedCategories: this.stringArray(state.selected_categories),
      selectedTopicSlug: this.stringOrNull(state.selected_topic_slug),
      selectedTopicName: this.stringOrNull(state.selected_topic_name),
      selectedTopics: this.stringArray(state.selected_topics),
      selectedTool: this.stringOrNull(state.selected_tool),
      matchedRuleId: this.stringOrNull(state.matched_rule_id),
      extractedFacts: this.objectRecord(state.extracted_facts),
      missingFacts: this.stringArray(state.missing_facts),
      askedMissingFacts: this.stringArray(state.asked_missing_facts),
      nextQuestion: this.stringOrNull(state.next_question),
      verificationStatus: this.stringOrNull(state.verification_status),
      verificationChecks: this.stringArray(state.verification_checks),
      unsupportedClaims: this.stringArray(state.unsupported_claims),
      reflectionVerdict: this.stringOrNull(state.reflection_verdict),
      evidenceSufficiency: this.stringOrNull(state.evidence_sufficiency),
      nextAction: this.stringOrNull(state.next_action),
      criticVerdict: this.stringOrNull(state.critic_verdict),
      evidenceGateVerdict: this.stringOrNull(state.evidence_gate_verdict),
      terminationReason: this.stringOrNull(state.termination_reason),
      failureStage: this.stringOrNull(state.failure_stage),
      retryCount: this.numberOrZero(state.retry_count),
      revisionCount: this.numberOrZero(state.revision_count),
      tokenUsage: this.numberRecord(state.token_usage),
    };
  }

  private stringArray(value: unknown): string[] {
    return Array.isArray(value)
      ? value.filter((item): item is string => typeof item === 'string')
      : [];
  }

  private stringOrNull(value: unknown): string | null {
    return typeof value === 'string' ? value : null;
  }

  private numberOrZero(value: unknown): number {
    return typeof value === 'number' && Number.isFinite(value) ? value : 0;
  }

  private numberRecord(value: unknown): Record<string, number> | undefined {
    if (!value || typeof value !== 'object' || Array.isArray(value)) {
      return undefined;
    }

    const result: Record<string, number> = {};
    for (const [key, item] of Object.entries(value)) {
      if (typeof item === 'number' && Number.isFinite(item)) {
        result[key] = item;
      }
    }
    return Object.keys(result).length ? result : undefined;
  }

  private objectRecord(value: unknown): Record<string, unknown> {
    if (!value || typeof value !== 'object' || Array.isArray(value)) {
      return {};
    }
    return { ...value };
  }
}
