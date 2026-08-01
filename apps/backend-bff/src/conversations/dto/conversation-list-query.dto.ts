import { Type } from 'class-transformer';
import { IsIn, IsInt, IsOptional, Max, Min } from 'class-validator';
import type { ConversationStatus } from '../entities/conversation.entity';

export class ConversationListQueryDto {
  @IsIn(['active', 'archived'])
  @IsOptional()
  status?: ConversationStatus = 'active';

  @Type(() => Number)
  @IsInt()
  @Min(1)
  @Max(100)
  @IsOptional()
  limit?: number = 20;

  @Type(() => Number)
  @IsInt()
  @Min(0)
  @IsOptional()
  offset?: number = 0;
}
