import { IsBoolean, IsOptional, IsString, MaxLength } from 'class-validator';

export class UpdateUserPreferencesDto {
  @IsString()
  @MaxLength(20)
  @IsOptional()
  locale?: string;

  @IsString()
  @MaxLength(80)
  @IsOptional()
  defaultCategory?: string;

  @IsBoolean()
  @IsOptional()
  streamResponses?: boolean;
}
