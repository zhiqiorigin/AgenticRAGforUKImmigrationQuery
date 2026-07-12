import { Module } from '@nestjs/common';
import { CasesModule } from '../cases/cases.module';
import { ConversationsModule } from '../conversations/conversations.module';
import { PythonModule } from '../python/python.module';
import { ChatController } from './chat.controller';
import { ChatResponseMapper } from './chat-response.mapper';
import { ChatService } from './chat.service';

@Module({
  imports: [CasesModule, ConversationsModule, PythonModule],
  controllers: [ChatController],
  providers: [ChatService, ChatResponseMapper],
  exports: [ChatService],
})
export class ChatModule {}
