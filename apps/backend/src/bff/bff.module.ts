import { Module } from '@nestjs/common';
import { APP_INTERCEPTOR } from '@nestjs/core';
import { BffChatController } from './controllers/bff-chat.controller';
import { BffDocumentsController } from './controllers/bff-documents.controller';
import { BffHealthController } from './controllers/bff-health.controller';
import { BffImportRunsController } from './controllers/bff-import-runs.controller';
import { BffKnowledgeBaseController } from './controllers/bff-knowledge-base.controller';
import { PythonBackendClient } from './python-backend.client';
import { TrafficMetricsInterceptor } from './traffic-metrics.interceptor';
import { TrafficMetricsService } from './traffic-metrics.service';

@Module({
  controllers: [
    BffChatController,
    BffDocumentsController,
    BffHealthController,
    BffImportRunsController,
    BffKnowledgeBaseController,
  ],
  providers: [
    PythonBackendClient,
    TrafficMetricsService,
    {
      provide: APP_INTERCEPTOR,
      useClass: TrafficMetricsInterceptor,
    },
  ],
  exports: [PythonBackendClient, TrafficMetricsService],
})
export class BffModule {}
