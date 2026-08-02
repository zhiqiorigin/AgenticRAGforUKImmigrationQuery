import { Global, Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { AuditLogService } from './audit-log.service';
import { DurableAuditLogRecord } from '../monitoring/entities/observability.entity';

@Global()
@Module({
  imports: [TypeOrmModule.forFeature([DurableAuditLogRecord])],
  providers: [AuditLogService],
  exports: [AuditLogService],
})
export class AuditModule {}
