import { PublicAgentEvent } from '../../python/dto/public-agent-event.dto';
import { AgenticChatResponseDto } from './chat-response.dto';

export type ChatStreamEventDto = PublicAgentEvent<AgenticChatResponseDto>;
