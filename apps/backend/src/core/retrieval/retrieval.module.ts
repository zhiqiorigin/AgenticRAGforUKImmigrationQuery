import { Module } from '@nestjs/common';
import { VectorizationModule } from '../vectorization/vectorization.module';
import { RetrievalService } from './retrieval.service';

@Module({
  imports: [VectorizationModule],
  providers: [RetrievalService],
  exports: [RetrievalService],
})
export class RetrievalModule {}
