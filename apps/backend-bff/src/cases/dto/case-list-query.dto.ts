import { Type } from 'class-transformer';
import { IsIn, IsInt, IsOptional, Max, Min } from 'class-validator';
import type { VisaCaseStatus } from '../entities/visa-case.entity';

export class CaseListQueryDto {
  @IsIn(['active', 'archived'])
  @IsOptional()
  status?: VisaCaseStatus = 'active';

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
