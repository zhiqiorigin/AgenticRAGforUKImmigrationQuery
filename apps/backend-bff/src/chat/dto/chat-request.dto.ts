import {
  ArrayMaxSize,
  IsIn,
  IsInt,
  IsArray,
  IsOptional,
  IsString,
  IsUUID,
  Max,
  Min,
  MaxLength,
  MinLength,
  ValidateNested,
} from 'class-validator';
import { Type } from 'class-transformer';

export class ChatImageAttachmentDto {
  @IsUUID()
  id!: string;

  @IsString()
  @MaxLength(160)
  name!: string;

  @IsIn(['image/jpeg', 'image/png', 'image/webp'])
  mediaType!: 'image/jpeg' | 'image/png' | 'image/webp';

  @IsString()
  @MaxLength(5_600_000)
  dataUrl!: string;

  @IsInt()
  @Max(4 * 1024 * 1024)
  size!: number;

  @IsInt()
  @IsOptional()
  width?: number;

  @IsInt()
  @IsOptional()
  height?: number;
}

export class AgenticChatRequestDto {
  @IsString()
  @MinLength(1)
  @MaxLength(5000)
  question!: string;

  @IsString()
  @IsOptional()
  knowledge_base_id?: string;

  @IsString()
  @IsOptional()
  conversation_id?: string;

  @IsString()
  @IsOptional()
  conversationId?: string;

  @IsString()
  @IsOptional()
  caseId?: string;

  @IsString()
  @IsOptional()
  runId?: string;

  /** Last public Agent event successfully applied by the client. */
  @IsInt()
  @Min(-1)
  @IsOptional()
  afterSequence?: number;

  @IsArray()
  @ArrayMaxSize(4)
  @ValidateNested({ each: true })
  @Type(() => ChatImageAttachmentDto)
  @IsOptional()
  attachments?: ChatImageAttachmentDto[];

  @IsArray()
  @ArrayMaxSize(4)
  @IsUUID('4', { each: true })
  @IsOptional()
  attachmentIds?: string[];
}
