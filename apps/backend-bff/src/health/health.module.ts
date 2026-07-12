import { Module } from '@nestjs/common';
import { PythonModule } from '../python/python.module';
import { HealthController } from './health.controller';
import { HealthService } from './health.service';

@Module({
  imports: [PythonModule],
  controllers: [HealthController],
  providers: [HealthService],
  exports: [HealthService],
})
export class HealthModule {}
