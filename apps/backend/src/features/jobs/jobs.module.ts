import { Module, forwardRef } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { JobsController } from './jobs.controller';
import { JobsService } from './jobs.service';
import { JobEntity } from './entities/job.entity';
import { FilesModule } from '../files/files.module';
import { KnowledgeBaseModule } from '../knowledgeBase/knowledgeBase.module';
import { VectorizationModule } from '../../core/vectorization/vectorization.module';

@Module({
  imports: [
    TypeOrmModule.forFeature([JobEntity]),
    forwardRef(() => FilesModule), // 使用 forwardRef 打破循环依赖
    forwardRef(() => KnowledgeBaseModule), // 使用 forwardRef 打破循环依赖
    forwardRef(() => VectorizationModule), // 使用 forwardRef 打破循环依赖
  ],
  controllers: [JobsController],
  providers: [JobsService],
  exports: [JobsService],
})
export class JobsModule {}