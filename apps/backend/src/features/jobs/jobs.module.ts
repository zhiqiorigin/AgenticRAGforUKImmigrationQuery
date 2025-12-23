import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { JobsController } from './jobs.controller';
import { JobsService } from './jobs.service';
import { JobEntity } from './entities/job.entity';
import { FilesModule } from '../files/files.module';
import { VectorizationModule } from '../../core/vectorization/vectorization.module';

@Module({
  imports: [
    TypeOrmModule.forFeature([JobEntity]),
    FilesModule, // 导入文件模块以使用FilesService
    VectorizationModule, // 导入向量化模块
  ],
  controllers: [JobsController],
  providers: [JobsService],
  exports: [JobsService],
})
export class JobsModule {}