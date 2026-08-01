import {
  IsInt,
  IsObject,
  IsOptional,
  IsString,
  Max,
  MaxLength,
  Min,
} from 'class-validator';

export class CreateCaseDto {
  @IsString()
  @MaxLength(120)
  @IsOptional()
  title?: string;

  @IsString()
  @MaxLength(80)
  @IsOptional()
  route?: string;

  @IsString()
  @MaxLength(80)
  @IsOptional()
  nationality?: string;

  @IsString()
  @MaxLength(80)
  @IsOptional()
  location?: string;

  @IsString()
  @MaxLength(80)
  @IsOptional()
  stage?: string;

  @IsInt()
  @Min(0)
  @Max(20)
  @IsOptional()
  dependants?: number;

  @IsObject()
  @IsOptional()
  knownFacts?: Record<string, unknown>;

  @IsObject()
  @IsOptional()
  workflow?: Record<string, unknown>;
}
