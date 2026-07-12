// id-param.dto.ts
import { IsUUID } from 'class-validator';

export class IdParamDto {
  @IsUUID('4')
  id: string;
}
