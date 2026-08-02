import {
  IsIn,
  IsOptional,
  IsString,
  MaxLength,
  MinLength,
} from 'class-validator';

export class DecideApplicationProposalChangeDto {
  @IsIn(['accept', 'reject', 'edited'])
  decision!: 'accept' | 'reject' | 'edited';

  @IsOptional()
  @IsString()
  @MaxLength(4000)
  editedValue?: string | null;
}

export class ApplyApplicationProposalDto {
  @IsString()
  @MinLength(8)
  @MaxLength(128)
  idempotencyKey!: string;
}

