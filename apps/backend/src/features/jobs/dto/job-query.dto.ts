import { PaginationQueryDto } from '../../../common/dto';
import { IsOptional, IsEnum } from 'class-validator';
import { JobStatus, JobType } from '../entities/job.entity';

export class JobQueryDto extends PaginationQueryDto {
  @IsOptional()
  @IsEnum(JobStatus)
  status?: JobStatus;

  @IsOptional()
  @IsEnum(JobType)
  type?: JobType;
}
