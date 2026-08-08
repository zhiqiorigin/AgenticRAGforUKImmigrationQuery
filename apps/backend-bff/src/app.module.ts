import { Module } from '@nestjs/common';
import { ConfigModule, ConfigService } from '@nestjs/config';
import { TypeOrmModule } from '@nestjs/typeorm';
import { APP_FILTER, APP_GUARD, APP_INTERCEPTOR } from '@nestjs/core';
import { AppController } from './app.controller';
import { AppService } from './app.service';
import { AuditModule } from './audit/audit.module';
import { AuthModule } from './auth/auth.module';
import { AuthGuard } from './auth/guards/auth.guard';
import { CasesModule } from './cases/cases.module';
import { CacheModule } from './common/cache';
import { AllExceptionsFilter } from './common/filters';
import { RateLimitGuard } from './common/guards';
import {
  RequestIdInterceptor,
  LoggingInterceptor,
} from './common/interceptors';
import { ChatModule } from './chat/chat.module';
import { ConversationsModule } from './conversations/conversations.module';
import { HealthModule } from './health/health.module';
import { SsrModule } from './ssr';
import { ImportRunsModule } from './import-runs/import-runs.module';
import { MonitoringModule } from './monitoring/monitoring.module';
import { PolicyModule } from './policy/policy.module';
import { UsersModule } from './users/users.module';
import { nestDatabaseOptions } from './database/typeorm.options';

@Module({
  imports: [
    ConfigModule.forRoot({
      isGlobal: true,
      envFilePath: '.env',
    }),
    TypeOrmModule.forRootAsync({
      inject: [ConfigService],
      useFactory: nestDatabaseOptions,
    }),
    AuditModule,
    AuthModule,
    CacheModule,
    MonitoringModule,
    UsersModule,
    CasesModule,
    ConversationsModule,
    ChatModule,
    HealthModule,
    ImportRunsModule,
    PolicyModule,
    SsrModule,
  ],
  controllers: [AppController],
  providers: [
    AppService,
    {
      provide: APP_GUARD,
      useClass: RateLimitGuard,
    },
    {
      provide: APP_GUARD,
      useClass: AuthGuard,
    },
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
