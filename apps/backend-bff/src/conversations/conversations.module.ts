import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { ConversationsController } from './conversations.controller';
import { ConversationsRepository } from './conversations.repository';
import { ConversationsService } from './conversations.service';
import { CasesModule } from '../cases/cases.module';
import {
  ConversationMessageRecord,
  ConversationRecordEntity,
} from './entities/conversation.entity';

@Module({
  imports: [
    CasesModule,
    TypeOrmModule.forFeature([
      ConversationRecordEntity,
      ConversationMessageRecord,
    ]),
  ],
  controllers: [ConversationsController],
  providers: [ConversationsService, ConversationsRepository],
  exports: [ConversationsService],
})
export class ConversationsModule {}
