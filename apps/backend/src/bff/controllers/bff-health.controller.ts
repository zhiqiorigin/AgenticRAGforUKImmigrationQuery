import { Controller, Get } from '@nestjs/common';
import { PythonBackendClient } from '../python-backend.client';
import { TrafficMetricsService } from '../traffic-metrics.service';

@Controller()
export class BffHealthController {
  constructor(
    private readonly pythonBackend: PythonBackendClient,
    private readonly metrics: TrafficMetricsService,
  ) {}

  @Get('health')
  health() {
    return this.pythonBackend.get('/api/health');
  }

  @Get('bff/health')
  bffHealth() {
    return {
      status: 'ok',
      service: 'uk-visa-helper-bff',
    };
  }

  @Get('bff/metrics')
  bffMetrics() {
    return this.metrics.snapshot();
  }
}
