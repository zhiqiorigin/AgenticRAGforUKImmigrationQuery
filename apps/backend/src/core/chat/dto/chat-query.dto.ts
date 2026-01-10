import { IsString, IsOptional, IsBoolean, IsNumber, IsObject } from 'class-validator';

export class ChatOptionsDto {
  @IsOptional()
  @IsNumber()
  topK?: number;

  @IsOptional()
  @IsNumber()
  maxContextLength?: number;

  @IsOptional()
  @IsObject()
  generationOptions?: any;

  @IsOptional()
  @IsBoolean()
  advancedRetrieval?: boolean;
}

export class ChatQueryDto {
  @IsString()
  question: string;

  @IsOptional()
  @IsString()
  knowledgeBaseId?: string; 

  @IsOptional()
  @IsString()
  vectorNamespace?: string;

  @IsOptional()
  @IsObject()
  options?: ChatOptionsDto;
}
