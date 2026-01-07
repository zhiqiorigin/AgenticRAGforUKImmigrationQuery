import { IsString, IsOptional, IsBoolean, IsNumber, IsObject } from 'class-validator';

export class RagOptionsDto {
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

export class RagQueryDto {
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
  options?: RagOptionsDto;
}
