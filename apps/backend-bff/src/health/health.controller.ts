import { Controller, Get } from '@nestjs/common';
import { HealthService } from './health.service';

@Controller()
export class HealthController {
  constructor(private readonly healthService: HealthService) {}

  @Get('bff/health')
  bffHealth() {
    return this.healthService.bffHealth();
  }

  @Get('python/health')
  pythonHealth() {
    return this.healthService.pythonHealth();
  }

  @Get('health')
  legacyHealth() {
    return this.healthService.pythonHealth();
  }
}
