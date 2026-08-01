import { IsIn, IsOptional, IsString, MaxLength } from 'class-validator';
import type { ConversationStatus } from '../entities/conversation.entity';

export class UpdateConversationDto {
  @IsString()
  @MaxLength(120)
  @IsOptional()
  title?: string;

  @IsIn(['active', 'archived'])
  @IsOptional()
  status?: ConversationStatus;
}
