import { Module } from '@nestjs/common';
import { ConfigModule, ConfigService } from '@nestjs/config';
import { TypeOrmModule } from '@nestjs/typeorm';
import { APP_FILTER, APP_INTERCEPTOR } from '@nestjs/core';
import { AppController } from './app.controller';
import { AppService } from './app.service';
import { ChatModule } from './core/chat/chat.module';
import { LLMModule } from './core/llm/llm.module';
import { VectorizationModule } from './core/vectorization/vectorization.module';
import { FilesModule } from './features/files/files.module';
import { KnowledgeBaseModule } from './features/knowledgeBase/knowledgeBase.module';
import { AllExceptionsFilter } from './common/filters';
import { RequestIdInterceptor, LoggingInterceptor } from './common/interceptors';

@Module({
  imports: [
    ConfigModule.forRoot({
      isGlobal: true, // 让配置在全局可用，无需在每个模块重复导入
      envFilePath: '.env', // 指定 .env 文件路径
    }),
    TypeOrmModule.forRootAsync({
      imports: [ConfigModule],
      inject: [ConfigService],
      useFactory: (configService: ConfigService) => ({
        type: 'postgres',
        url: configService.get<string>('DATABASE_URL') || 'postgresql://postgres:postgres@localhost:5432/memora_db',
        autoLoadEntities: true,
        synchronize: true, // 开发环境自动同步表结构，生产环境请设置为 false
        logging: false,
      }),
    }),
    ChatModule,
    LLMModule,
    VectorizationModule,
    FilesModule,
    KnowledgeBaseModule,
  ],
  controllers: [AppController],
  providers: [
    AppService,
    {
      provide: APP_FILTER,
      useClass: AllExceptionsFilter,
    },
    {
      provide: APP_INTERCEPTOR,
      useClass: RequestIdInterceptor,
    },
    {
      provide: APP_INTERCEPTOR,
      useClass: LoggingInterceptor,
    },
  ],
})
export class AppModule {}
