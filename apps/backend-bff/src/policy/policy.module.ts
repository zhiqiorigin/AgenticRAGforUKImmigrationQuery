import { Module } from '@nestjs/common';
import { PythonModule } from '../python/python.module';
import { PolicyController } from './policy.controller';
import { PolicyMapper } from './policy.mapper';
import { PolicyService } from './policy.service';

@Module({
  imports: [PythonModule],
  controllers: [PolicyController],
  providers: [PolicyService, PolicyMapper],
  exports: [PolicyService],
})
export class PolicyModule {}
