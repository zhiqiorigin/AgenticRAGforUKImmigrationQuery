import { Injectable, Logger, Inject } from '@nestjs/common';
import type { LLMService, ChatMessage, ChatOptions, ChatResponse } from '../../llm/interfaces/llm.interface';
import { RagRetrievalService } from './rag-retrieval.service';
import { RagPromptService } from './rag-prompt.service';

@Injectable()
export class RagGenerationService {
    private readonly logger = new Logger(RagGenerationService.name);

    constructor(
        @Inject('LLMService')
        private readonly llmService: LLMService,
        private readonly retrievalService: RagRetrievalService,
        private readonly promptService: RagPromptService,
    ) {
        this.logger.log('RAG Generation Service initialized with LLM, Retrieval and Prompt services');
    }

    /**
     * 基础对话模式 (Pure Chat)
     * 直接与 LLM 对话，不带知识库上下文
     */
    async chat(message: string, options?: ChatOptions): Promise<ChatResponse> {
        this.logger.log(`Chat request: ${message.substring(0, 50)}...`);

        try {
            const messages: ChatMessage[] = [
                {
                    role: 'system',
                    content: '你是一个智能助手 Memora。请用简洁、专业的语言回答用户问题。'
                },
                {
                    role: 'user',
                    content: message
                }
            ];

            return await this.llmService.chat(messages, options);
        } catch (error) {
            this.logger.error('Chat generation failed', error);
            throw error;
        }
    }

    /**
     * 完整RAG流程 (Retrieval + Generation)
     * 1. 检索相关文档
     * 2. 构建上下文和提示
     * 3. 生成答案
     */
    async generateRAGAnswer(
        question: string,
        options: {
            topK?: number;
            maxContextLength?: number;
            generationOptions?: ChatOptions;
            advancedRetrieval?: boolean;
            collectionName?: string;
            embeddingConfig?: { provider: string; model: string };
        } = {}
    ): Promise<{
        answer: string;
        citations: any[];
        usage?: any;
        metadata?: Record<string, any>;
        retrieval: {
            retrievedDocs: number;
            contextLength: number;
            scores: number[];
        };
    }> {
        this.logger.log(`RAG generation for: ${question.substring(0, 50)}...`);

        const { generationOptions, advancedRetrieval = false, collectionName, embeddingConfig } = options;

        try {
            // 1. 执行检索和上下文构建
            const retrievalResult = advancedRetrieval
                ? await this.retrievalService.advancedRetrieval(question, options)
                : await this.retrievalService.retrieveAndBuildContext(question, options);

            // 2. 构造RAG提示词
            const promptTemplate = this.promptService.getBasicRagPrompt(question, retrievalResult.context);

            // 3. 调用LLM生成答案
            const messages: ChatMessage[] = [
                {
                    role: 'system',
                    content: promptTemplate.systemPrompt
                },
                {
                    role: 'user',
                    content: promptTemplate.userPrompt
                }
            ];

            const llmResponse = await this.llmService.chat(messages, generationOptions);

            return {
                answer: llmResponse.content,
                citations: retrievalResult.citations,
                usage: llmResponse.usage,
                metadata: {
                    ...llmResponse.metadata,
                    retrieval: {
                        method: advancedRetrieval ? 'advanced' : 'basic',
                        totalRetrieved: retrievalResult.retrievedDocs?.length || 0,
                        contextLength: retrievalResult.context?.length || 0,
                    }
                },
                retrieval: {
                    retrievedDocs: retrievalResult.retrievedDocs?.length || 0,
                    contextLength: retrievalResult.context?.length || 0,
                    scores: retrievalResult.scores || [],
                },
            };
        } catch (error) {
            this.logger.error('RAG generation failed', error);
            throw error;
        }
    }

    /**
     * 兼容旧接口的RAG方法
     * @deprecated 建议使用 generateRAGAnswer
     */
    async generateAnswer(question: string, context: any[], options?: ChatOptions): Promise<{
        answer: string;
        citations: any[];
        usage?: any;
        metadata?: Record<string, any>;
    }> {
        this.logger.warn('Using deprecated generateAnswer method, consider using generateRAGAnswer');

        const contextText = context.map(c => c.pageContent).join('\n\n');
        const systemPrompt = `你是一个专业的知识库助手。请基于以下提供的上下文信息回答用户问题。
如果上下文不包含答案，请直接说明"根据现有知识库无法回答"。
请保持回答准确、客观，并引用上下文中的关键信息。

上下文信息:
${contextText}`;

        try {
            const messages: ChatMessage[] = [
                {
                    role: 'system',
                    content: systemPrompt
                },
                {
                    role: 'user',
                    content: question
                }
            ];

            const response = await this.llmService.chat(messages, options);

            return {
                answer: response.content,
                citations: context.map(c => c.metadata),
                usage: response.usage,
                metadata: response.metadata,
            };
        } catch (error) {
            this.logger.error('RAG generation failed', error);
            throw error;
        }
    }

    /**
     * 获取LLM信息
     */
    getLLMInfo() {
        return this.llmService.getInfo();
    }

    /**
     * 获取检索服务统计
     */
    async getRetrievalStats() {
        return this.retrievalService.getRetrievalStats();
    }
}
