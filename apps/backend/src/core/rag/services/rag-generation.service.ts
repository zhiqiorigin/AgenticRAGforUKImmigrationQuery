import { Injectable, Logger, OnModuleInit } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { ChatOpenAI } from '@langchain/openai';
import { ChatOllama } from '@langchain/ollama';
import { BaseChatModel } from '@langchain/core/language_models/chat_models';
import { HumanMessage, SystemMessage } from '@langchain/core/messages';

@Injectable()
export class RagGenerationService implements OnModuleInit {
    private readonly logger = new Logger(RagGenerationService.name);
    private chatModel: BaseChatModel;

    constructor(private configService: ConfigService) { }

    onModuleInit() {
        const provider = this.configService.get<string>('AI_PROVIDER');
        const modelName = this.configService.get<string>('AI_CHAT_MODEL');
        const baseURL = this.configService.get<string>('AI_BASE_URL');

        this.logger.log(`Initializing Chat Model: ${provider} / ${modelName}`);

        if (provider === 'ollama') {
            this.chatModel = new ChatOllama({
                baseUrl: baseURL || 'http://localhost:11434',
                model: modelName || 'deepseek-r1:1.5b',
                temperature: 0.7,
            });
        } else {
            // Default to OpenAI / DeepSeek (OpenAI Compatible)
            this.chatModel = new ChatOpenAI({
                openAIApiKey: this.configService.get<string>('OPENAI_API_KEY'),
                modelName: modelName || 'gpt-4o-mini',
                temperature: 0.7,
                configuration: baseURL ? { baseURL } : undefined,
            });
        }
    }

    /**
     * 基础对话模式 (Pure Chat)
     * 直接与 LLM 对话，不带知识库上下文
     */
    async chat(message: string) {
        this.logger.log(`Chat request: ${message.substring(0, 50)}...`);

        try {
            const response = await this.chatModel.invoke([
                new SystemMessage('你是一个智能助手 Memora。请用简洁、专业的语言回答用户问题。'),
                new HumanMessage(message),
            ]);

            return {
                content: response.content,
                usage: response.response_metadata?.tokenUsage,
            };
        } catch (error) {
            this.logger.error('Chat generation failed', error);
            throw error;
        }
    }

    /**
     * RAG 模式 (Context-Aware Chat)
     * 基于检索到的上下文生成回答
     */
    async generateAnswer(question: string, context: any[]) {
        this.logger.log(`RAG generation for: ${question}`);

        const contextText = context.map(c => c.pageContent).join('\n\n');

        // 简单的 Prompt 模板，后续可升级为 ChatPromptTemplate
        const systemPrompt = `你是一个专业的知识库助手。请基于以下提供的上下文信息回答用户问题。
如果上下文不包含答案，请直接说明"根据现有知识库无法回答"。
请保持回答准确、客观，并引用上下文中的关键信息。

    上下文信息:
    ${contextText}`;

        try {
            const response = await this.chatModel.invoke([
                new SystemMessage(systemPrompt),
                new HumanMessage(question),
            ]);

            return {
                answer: response.content,
                citations: context.map(c => c.metadata),
                usage: response.response_metadata?.tokenUsage,
            };
        } catch (error) {
            this.logger.error('RAG generation failed', error);
            throw error;
        }
    }
}
