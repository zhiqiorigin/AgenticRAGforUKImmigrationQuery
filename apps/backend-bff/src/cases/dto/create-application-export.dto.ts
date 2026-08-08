import { Transform } from 'class-transformer';
import {
  IsBoolean,
  IsIn,
  IsInt,
  IsObject,
  IsOptional,
  Min,
} from 'class-validator';

export class CreateApplicationExportDto {
  @IsIn(['pdf', 'zip'])
  format!: 'pdf' | 'zip';

  @IsInt()
  @Min(1)
  workflowVersion!: number;

  @IsObject()
  workflow!: Record<string, unknown>;

  @IsObject()
  form!: Record<string, unknown>;

  @IsOptional()
  @Transform(({ value }) => value === true || value === 'true')
  @IsBoolean()
  includeManifest = false;
}
