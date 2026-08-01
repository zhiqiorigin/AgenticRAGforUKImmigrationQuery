import {
  IsInt,
  IsObject,
  IsOptional,
  IsString,
  Max,
  MaxLength,
  Min,
  MinLength,
} from 'class-validator';

export class AgenticChatRequestDto {
  @IsString()
  @MinLength(1)
  @MaxLength(5000)
  question!: string;

  @IsInt()
  @Min(1)
  @Max(20)
  @IsOptional()
  top_k?: number = 10;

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
  category?: string;

  @IsObject()
  @IsOptional()
  known_facts?: Record<string, unknown>;

  @IsString()
  @IsOptional()
  prior_intent?: string;
}
