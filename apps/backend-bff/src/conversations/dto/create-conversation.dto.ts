import { IsIn, IsOptional, IsString, MaxLength } from 'class-validator';
import type { ConversationMode } from '../entities/conversation.entity';

export class CreateConversationDto {
  @IsString()
  @MaxLength(120)
  @IsOptional()
  title?: string;

  @IsIn(['agentic', 'rag'])
  @IsOptional()
  mode?: ConversationMode = 'agentic';

  @IsString()
  @IsOptional()
  caseId?: string;
}
