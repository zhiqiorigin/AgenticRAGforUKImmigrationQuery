import { Global, Module } from '@nestjs/common';
import { APP_INTERCEPTOR } from '@nestjs/core';
import { TypeOrmModule } from '@nestjs/typeorm';
import {
  AgentRunRecord,
  LlmUsageRecord,
  ProductEventRecord,
} from './entities/observability.entity';
import { MonitoringController } from './monitoring.controller';
import { ObservabilityService } from './observability.service';
import { OperationsAccessGuard } from './operations-access.guard';
import { TrafficMonitoringInterceptor } from './traffic-monitoring.interceptor';
import { TrafficMonitoringService } from './traffic-monitoring.service';

@Global()
@Module({
  imports: [
    TypeOrmModule.forFeature([
      AgentRunRecord,
      LlmUsageRecord,
      ProductEventRecord,
    ]),
  ],
  controllers: [MonitoringController],
  providers: [
    TrafficMonitoringService,
    ObservabilityService,
    OperationsAccessGuard,
    {
      provide: APP_INTERCEPTOR,
      useClass: TrafficMonitoringInterceptor,
    },
  ],
  exports: [TrafficMonitoringService, ObservabilityService],
})
export class MonitoringModule {}
