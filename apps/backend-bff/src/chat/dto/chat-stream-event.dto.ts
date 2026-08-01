import {
  AgenticChatResponseDto,
  PublicAgentProgressStage,
} from './chat-response.dto';

export interface ChatStreamProgressEventDto {
  type: 'progress';
  stage: PublicAgentProgressStage;
  label: string;
  detail?: string;
}

export interface ChatStreamMessageDeltaEventDto {
  type: 'message_delta';
  delta: string;
}

export interface ChatStreamFinalEventDto {
  type: 'final';
  response: AgenticChatResponseDto;
}

export interface ChatStreamErrorEventDto {
  type: 'error';
  error: {
    code:
      | 'timeout'
      | 'cancelled'
      | 'client_disconnect'
      | 'upstream_error'
      | 'internal_error';
    message: string;
    statusCode?: number;
  };
}

export interface ChatStreamDoneEventDto {
  type: 'done';
}

export type ChatStreamEventDto =
  | ChatStreamProgressEventDto
  | ChatStreamMessageDeltaEventDto
  | ChatStreamFinalEventDto
  | ChatStreamErrorEventDto
  | ChatStreamDoneEventDto;
