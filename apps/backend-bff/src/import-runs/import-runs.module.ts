import { Module } from '@nestjs/common';
import { PythonModule } from '../python/python.module';
import { ImportRunsController } from './import-runs.controller';
import { ImportRunsService } from './import-runs.service';

@Module({
  imports: [PythonModule],
  controllers: [ImportRunsController],
  providers: [ImportRunsService],
})
export class ImportRunsModule {}
