import { Module } from '@nestjs/common';
import { LLMModule } from '../llm/llm.module';
import { RetrievalModule } from '../retrieval/retrieval.module';
import { WorkflowService } from './workflow.service';
import { PromptService } from './prompt.service';

@Module({
  imports: [LLMModule, RetrievalModule],
  providers: [WorkflowService, PromptService],
  exports: [WorkflowService],
})
export class WorkflowModule {}
