import { PartialType } from '@nestjs/mapped-types';
import { IsIn, IsOptional } from 'class-validator';
import { CreateCaseDto } from './create-case.dto';
import type { VisaCaseStatus } from '../entities/visa-case.entity';

export class UpdateCaseDto extends PartialType(CreateCaseDto) {
  @IsIn(['active', 'archived'])
  @IsOptional()
  status?: VisaCaseStatus;
}
