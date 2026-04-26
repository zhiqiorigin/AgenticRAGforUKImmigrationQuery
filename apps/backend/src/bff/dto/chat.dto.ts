import { IsInt, IsObject, IsOptional, IsString, Max, Min } from 'class-validator';

export class BffChatRequestDto {
  @IsString()
  question!: string;

  @IsInt()
  @Min(1)
  @Max(20)
  @IsOptional()
  top_k?: number = 5;

  @IsString()
  @IsOptional()
  knowledge_base_id?: string;

  @IsString()
  @IsOptional()
  category?: string;

  @IsObject()
  @IsOptional()
  known_facts?: Record<string, unknown>;

  @IsString()
  @IsOptional()
  prior_intent?: string;

  @IsString()
  @IsOptional()
  system_prompt?: string;
}

export class BffSimpleChatRequestDto {
  @IsString()
  message!: string;

  @IsString()
  @IsOptional()
  system_prompt?: string;
}
