import {
  ArrayMaxSize,
  IsArray,
  IsIn,
  IsISO8601,
  IsObject,
  IsOptional,
  IsString,
  MaxLength,
  ValidateNested,
} from 'class-validator';
import { Type } from 'class-transformer';
import {
  PRODUCT_EVENT_NAMES,
  TELEMETRY_SCHEMA_VERSION,
} from '../observability.contracts';
import type { ProductEventName } from '../observability.contracts';

export class ProductTelemetryEventDto {
  @IsString()
  @MaxLength(64)
  eventId!: string;

  @IsIn([TELEMETRY_SCHEMA_VERSION])
  schemaVersion!: typeof TELEMETRY_SCHEMA_VERSION;

  @IsIn(PRODUCT_EVENT_NAMES)
  name!: ProductEventName;

  @IsISO8601()
  occurredAt!: string;

  @IsString()
  @MaxLength(80)
  sessionId!: string;

  @IsOptional()
  @IsString()
  @MaxLength(128)
  requestId?: string;

  @IsOptional()
  @IsString()
  @MaxLength(128)
  runId?: string;

  @IsOptional()
  @IsObject()
  dimensions?: Record<string, unknown>;
}

export class ProductTelemetryBatchDto {
  @IsArray()
  @ArrayMaxSize(50)
  @ValidateNested({ each: true })
  @Type(() => ProductTelemetryEventDto)
  events!: ProductTelemetryEventDto[];
}
