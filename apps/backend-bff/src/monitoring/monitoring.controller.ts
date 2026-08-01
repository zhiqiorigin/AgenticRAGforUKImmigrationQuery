import { Controller, Get } from '@nestjs/common';
import { TrafficMonitoringService } from './traffic-monitoring.service';

@Controller('bff')
export class MonitoringController {
  constructor(private readonly monitoring: TrafficMonitoringService) {}

  @Get('monitoring')
  monitoringSnapshot() {
    return this.monitoring.snapshot();
  }

  @Get('metrics')
  legacyMetricsSnapshot() {
    return this.monitoring.snapshot();
  }
}
