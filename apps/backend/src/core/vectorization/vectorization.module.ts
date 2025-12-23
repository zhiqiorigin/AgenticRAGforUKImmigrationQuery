import { Module } from '@nestjs/common';
import { ConfigModule } from '@nestjs/config';
import { VectorizationService } from './vectorization.service';

@Module({
  imports: [ConfigModule],
  providers: [
    VectorizationService,
    {
      provide: 'VectorizationService',
      useClass: VectorizationService,
    },
  ],
  exports: [
    'VectorizationService',
    VectorizationService,
  ],
})
export class VectorizationModule {}