import { IsInt, IsObject, Min } from 'class-validator';

export class UpdateFormDataDto {
  @IsInt()
  @Min(1)
  baseApplicationRevision!: number;

  @IsObject()
  values!: Record<string, string | null>;
}
