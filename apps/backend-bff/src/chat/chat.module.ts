import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { CasesModule } from '../cases/cases.module';
import { ConversationsModule } from '../conversations/conversations.module';
import { PythonModule } from '../python/python.module';
import { ChatController } from './chat.controller';
import { ChatImagesController } from './chat-images.controller';
import { ChatImagesService } from './chat-images.service';
import { ChatImageRecordEntity } from './entities/chat-image.entity';
import { ChatResponseMapper } from './chat-response.mapper';
import { ChatService } from './chat.service';

@Module({
  imports: [
    CasesModule,
    ConversationsModule,
    PythonModule,
    TypeOrmModule.forFeature([ChatImageRecordEntity]),
  ],
  controllers: [ChatController, ChatImagesController],
  providers: [ChatService, ChatResponseMapper, ChatImagesService],
  exports: [ChatService],
})
export class ChatModule {}
