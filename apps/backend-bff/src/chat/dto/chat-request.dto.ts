import {
  IsOptional,
  IsString,
  MaxLength,
  MinLength,
} from 'class-validator';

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
}
