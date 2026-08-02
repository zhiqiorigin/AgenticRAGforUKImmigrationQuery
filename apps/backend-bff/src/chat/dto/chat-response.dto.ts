export type PublicAgentProgressStage =
  | 'queued'
  | 'understanding_question'
  | 'retrieving_evidence'
  | 'reviewing_evidence'
  | 'generating_answer'
  | 'checking_answer'
  | 'preparing_citations'
  | 'completed';

export interface ChatCitationDto {
  id?: string;
  sourceId: string;
  title: string;
  url: string;
  policyPageId?: string;
  category?: string | null;
  sectionTitle?: string | null;
  snippet: string;
  score?: number;
}

export interface PublicAgentStateDto {
  mode?: string;
  needsClarification: boolean;
  intent?: string | null;
  selectedCategories: string[];
  selectedTopicSlug?: string | null;
  selectedTopicName?: string | null;
  selectedTopics: string[];
  selectedTool?: string | null;
  matchedRuleId?: string | null;
  extractedFacts: Record<string, unknown>;
  missingFacts: string[];
  askedMissingFacts: string[];
  nextQuestion?: string | null;
  verificationStatus?: string | null;
  verificationChecks: string[];
  unsupportedClaims: string[];
  reflectionVerdict?: string | null;
  evidenceSufficiency?: string | null;
  nextAction?: string | null;
  criticVerdict?: string | null;
  evidenceGateVerdict?: string | null;
  terminationReason?: string | null;
  failureStage?: string | null;
  retryCount: number;
  revisionCount: number;
  tokenUsage?: Record<string, number>;
}

export interface AgenticChatResponseDto {
  question: string;
  answer: string;
  citations: ChatCitationDto[];
  retrievalCount: number;
  conversationId?: string | null;
  agentState: PublicAgentStateDto;
  runId?: string;
  applicationProposal?: Record<string, unknown> | null;
  applicationProposalDraft?: Record<string, unknown> | null;
  applicationProposalUnavailable?: {
    code: string;
    message: string;
  } | null;
  selectedApplicationCaseRef?: string | null;
  applicationTaskMode?: string | null;
  applicationCaseSelection?: Record<string, unknown> | null;
  /** Internal BFF-only data. ChatService removes it before persistence and response. */
  privateObservability?: Record<string, unknown> | null;
}
