import { IsString, IsNotEmpty, IsOptional, IsUUID } from 'class-validator';

export class CreateVectorizeJobDto {
  @IsString()
  @IsNotEmpty()
  // @IsUUID() // 如果 fileId 是 UUID
  fileId: string;

  @IsOptional()
  @IsString()
  // @IsUUID() // 如果 knowledgeBaseId 是 UUID
  knowledgeBaseId?: string;
}
