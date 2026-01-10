import { Module } from '@nestjs/common';
import { KnowledgeBaseModule } from '../../features/knowledgeBase/knowledgeBase.module';
import { WorkflowModule } from '../workflow/workflow.module';
import { ChatController } from './chat.controller';

@Module({
  imports: [WorkflowModule, KnowledgeBaseModule],
  controllers: [ChatController],
})
export class ChatModule {}
