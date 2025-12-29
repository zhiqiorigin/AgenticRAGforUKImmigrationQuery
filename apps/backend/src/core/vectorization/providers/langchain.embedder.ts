import { Injectable, Logger, OnModuleInit } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { OpenAIEmbeddings } from '@langchain/openai';
import { OllamaEmbeddings } from '@langchain/ollama';
import { Embeddings } from '@langchain/core/embeddings';
import { Embedder } from '../interfaces/vectorization.interface';

@Injectable()
export class LangChainEmbedder implements Embedder, OnModuleInit {
  private readonly logger = new Logger(LangChainEmbedder.name);
  private embeddings: Embeddings;
  private currentProvider: string;
  private currentModel: string;

  constructor(private configService: ConfigService) {}

  async onModuleInit() {
    // 初始化默认嵌入模型
    this.currentProvider = this.configService.get<string>('EMBEDDING_PROVIDER') || 'ollama';
    this.currentModel = this.configService.get<string>('EMBEDDING_MODEL') || 'nomic-embed-text';

    this.logger.log(`Config read - Provider: ${this.currentProvider}, Model: ${this.currentModel}`);

    await this.initializeEmbeddings();
  }

  private async initializeEmbeddings() {
    const apiKey = this.configService.get<string>('EMBEDDING_API_KEY');
    const baseUrl = this.configService.get<string>('EMBEDDING_BASE_URL');

    if (this.currentProvider === 'ollama') {
      this.embeddings = new OllamaEmbeddings({
        baseUrl: baseUrl || 'http://localhost:11434',
        model: this.currentModel,
      });
    } else {
      this.embeddings = new OpenAIEmbeddings({
        openAIApiKey: apiKey,
        modelName: this.currentModel,
        configuration: {
          baseURL: baseUrl,
        },
      });
    }

    this.logger.log(`Initialized embedder: ${this.currentProvider}/${this.currentModel}`);
  }

  /**
   * 对文本列表进行向量化
   */
  async embed(texts: string[]): Promise<number[][]> {
    try {
      const embeddings = await this.embeddings.embedDocuments(texts);
      this.logger.debug(`Embedded ${texts.length} texts`);
      return embeddings;
    } catch (error) {
      this.logger.error('Failed to embed texts', error);
      throw error;
    }
  }

  /**
   * 获取嵌入维度
   * 注意：这个方法可能需要根据模型动态确定
   */
  getDimensions(): number {
    // 这里可以根据模型返回正确的维度
    // 例如：text-embedding-ada-002 是 1536 维
    // nomic-embed-text 是 768 维
    // 暂时返回一个默认值，实际使用时应该查询模型
    return 768;
  }

  /**
   * 切换嵌入模型
   */
  async switchModel(provider: string, model: string): Promise<void> {
    // 验证参数
    this.validateModelConfig(provider, model);

    // 检查是否已经是当前模型
    if (this.currentProvider === provider && this.currentModel === model) {
      this.logger.log(`Model ${provider}/${model} is already active`);
      return;
    }

    this.logger.log(`Switching embedder from ${this.currentProvider}/${this.currentModel} to ${provider}/${model}`);

    // 临时保存旧配置，用于回滚
    const oldProvider = this.currentProvider;
    const oldModel = this.currentModel;

    try {
      // 更新配置
      this.currentProvider = provider;
      this.currentModel = model;

      // 尝试初始化新的 embeddings
      await this.initializeEmbeddings();

      this.logger.log(`Successfully switched to embedder: ${provider}/${model}`);
    } catch (error) {
      // 初始化失败，回滚配置
      this.currentProvider = oldProvider;
      this.currentModel = oldModel;
      this.logger.error(`Failed to switch model to ${provider}/${model}, rolled back to ${oldProvider}/${oldModel}`, error);
      throw new Error(`Model switch failed: ${error.message}`);
    }
  }

  /**
   * 验证模型配置
   */
  private validateModelConfig(provider: string, model: string): void {
    // 验证 provider
    const validProviders = ['ollama', 'openai'];
    if (!validProviders.includes(provider)) {
      throw new Error(`Invalid embedding provider: ${provider}. Must be one of: ${validProviders.join(', ')}`);
    }

    // 验证 model
    if (!model || typeof model !== 'string' || model.trim().length === 0) {
      throw new Error('Embedding model must be a non-empty string');
    }

    // 可以添加更具体的模型验证
    if (provider === 'openai' && !model.startsWith('text-embedding-')) {
      this.logger.warn(`OpenAI model ${model} may not be an embedding model`);
    }

    if (provider === 'ollama' && model.includes(' ')) {
      throw new Error('Ollama model name should not contain spaces');
    }
  }

  /**
   * 获取底层的 embeddings 实例（供 VectorStore 使用）
   */
  getEmbeddings(): Embeddings {
    return this.embeddings;
  }

  /**
   * 获取当前模型信息
   */
  getCurrentModel() {
    return {
      provider: this.currentProvider,
      model: this.currentModel,
    };
  }
}