import { Module, forwardRef } from '@nestjs/common';
import { ConfigModule } from '@nestjs/config';
import { FilesModule } from '../../features/files/files.module';
import { VectorizationService } from './vectorization.service';
import { VectorizationController } from './vectorization.controller';
import { FileLoader } from './providers/file.loader';
import { TextChunker } from './providers/text.chunker';
import { TextCleaner } from './providers/text.cleaner';
import { LangChainEmbedder } from './providers/langchain.embedder';
import { PGVectorStoreProvider } from './providers/pgvector.store';

@Module({
  imports: [
    ConfigModule,
    forwardRef(() => FilesModule), // 使用 forwardRef 打破循环依赖
  ],
  controllers: [VectorizationController],
  providers: [
    // 核心服务
    VectorizationService,
    {
      provide: 'VectorizationService',
      useClass: VectorizationService,
    },

    // 组件提供者
    {
      provide: 'Loader',
      useClass: FileLoader,
    },
    {
      provide: 'Chunker',
      useClass: TextChunker,
    },
    TextCleaner,
    {
      provide: 'Embedder',
      useClass: LangChainEmbedder,
    },
    {
      provide: 'VectorStore',
      useClass: PGVectorStoreProvider,
    },
  ],
  exports: [
    'VectorizationService',
    VectorizationService,
  ],
})
export class VectorizationModule {} 