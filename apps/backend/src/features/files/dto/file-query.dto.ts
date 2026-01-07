import { IsOptional, IsString } from 'class-validator';
import { PaginationQueryDto } from '../../../common/dto';

/**
 * 文件查询条件 DTO
 * 继承通用分页参数 (page, limit)
 */
export class FileQueryDto extends PaginationQueryDto {
  @IsOptional()
  @IsString()
  knowledgeBaseId?: string;

  @IsOptional()
  @IsString()
  search?: string;
}
