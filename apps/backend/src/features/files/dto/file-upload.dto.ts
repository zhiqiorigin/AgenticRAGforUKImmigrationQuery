import { IsString, IsNotEmpty } from 'class-validator';

/**
 * 文件上传 DTO
 * 注意：文件本身通过 @UploadedFile 获取，这里只包含附加字段
 */
export class FileUploadDto {
  @IsString()
  @IsNotEmpty()
  // @IsUUID() // 假设 KnowledgeBaseId 必须是 UUID
  knowledgeBaseId: string;
}
