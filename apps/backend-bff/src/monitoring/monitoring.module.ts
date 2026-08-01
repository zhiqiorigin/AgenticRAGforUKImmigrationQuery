import { Global, Module } from '@nestjs/common';
import { APP_INTERCEPTOR } from '@nestjs/core';
import { MonitoringController } from './monitoring.controller';
import { TrafficMonitoringInterceptor } from './traffic-monitoring.interceptor';
import { TrafficMonitoringService } from './traffic-monitoring.service';

@Global()
@Module({
  controllers: [MonitoringController],
  providers: [
    TrafficMonitoringService,
    {
      provide: APP_INTERCEPTOR,
      useClass: TrafficMonitoringInterceptor,
    },
  ],
  exports: [TrafficMonitoringService],
})
export class MonitoringModule {}
