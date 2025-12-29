import { Injectable, Logger, Inject } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { Mutex } from 'async-mutex';
import type { Loader, Chunker, Embedder, VectorStore, VectorizationService as IVectorizationService, VectorizationConfig, DocumentChunk, VectorSearchResult, ChunkOptions } from './interfaces/vectorization.interface';

@Injectable()
export class VectorizationService implements IVectorizationService {
  private readonly logger = new Logger(VectorizationService.name);
  private config: VectorizationConfig;
  private readonly modelSwitchMutex = new Mutex(); // 模型切换互斥锁

  constructor(
    private configService: ConfigService,
    @Inject('Loader') private readonly loader: Loader,
    @Inject('Chunker') private readonly chunker: Chunker,
    @Inject('Embedder') private readonly embedder: Embedder,
    @Inject('VectorStore') private readonly vectorStore: VectorStore,
  ) {
    // 初始化配置
    this.config = {
      embeddingProvider: this.configService.get<string>('EMBEDDING_PROVIDER') || 'ollama',
      embeddingModel: this.configService.get<string>('EMBEDDING_MODEL') || 'nomic-embed-text',
      embeddingApiKey: this.configService.get<string>('EMBEDDING_API_KEY'),
      embeddingBaseUrl: this.configService.get<string>('EMBEDDING_BASE_URL'),
      vectorStoreType: 'pgvector',
      collectionName: this.configService.get<string>('VECTOR_COLLECTION') || 'documents',
      databaseUrl: this.configService.get<string>('DATABASE_URL') || '',
    };
  }

  /**
   * 处理文件：加载、切分、向量化、存储
   */
  async processFile(
    filePath: string,
    fileId: string,
    originalName: string,
    chunkOptions?: ChunkOptions,
  ): Promise<{ chunks: DocumentChunk[]; storedIds: string[] }> {
    this.logger.log(`Processing file: ${originalName} (${fileId})`);

    // 1. 加载文件内容
    const content = await this.loader.load(filePath);

    // 2. 文本切分
    const chunks = await this.chunker.chunk(content, {
      ...chunkOptions,
      metadata: {
        ...(chunkOptions?.metadata || {}),
        file_id: fileId,
        original_name: originalName,
      },
    });

    this.logger.log(`Split into ${chunks.length} chunks`);

    // 3. 存储到向量数据库
    const storedIds = await this.vectorStore.addDocuments(chunks);

    this.logger.log(`Successfully processed ${chunks.length} chunks for file ${fileId}`);
    return { chunks, storedIds };
  }

  async addDocuments(documents: DocumentChunk[]): Promise<string[]> {
    return this.vectorStore.addDocuments(documents);
  }

  async similaritySearch(query: string, limit: number = 5): Promise<VectorSearchResult> {
    return this.vectorStore.similaritySearch(query, limit);
  }

  async deleteDocuments(ids: string[]): Promise<void> {
    return this.vectorStore.deleteDocuments(ids);
  }

  async getStoreInfo() {
    return this.vectorStore.getStoreInfo();
  }

  // 切换嵌入模型（线程安全：使用互斥锁防止并发覆盖）
  async switchEmbeddingModel(provider: string, model: string): Promise<void> {
    return this.modelSwitchMutex.runExclusive(async () => {
      this.logger.log(`Switching embedding model to ${provider}/${model}`);

      // 更新配置
      this.config.embeddingProvider = provider;
      this.config.embeddingModel = model;

      // 切换 embedder 模型
      if (typeof (this.embedder as any).switchModel === 'function') {
        await (this.embedder as any).switchModel(provider, model);
      }

      // 重新初始化 vectorStore（如果支持）
      if (typeof (this.vectorStore as any).reinitialize === 'function') {
        await (this.vectorStore as any).reinitialize();
      }

      this.logger.log(`Successfully switched to embedding model: ${provider}/${model}`);
    });
  }

  // 获取当前嵌入配置
  getCurrentEmbeddingConfig() {
    if (typeof (this.embedder as any).getCurrentModel === 'function') {
      return (this.embedder as any).getCurrentModel();
    }
    return { provider: 'unknown', model: 'unknown' };
  }

  // 获取各个组件的访问器（供高级使用）
  getLoader(): Loader {
    return this.loader;
  }

  getChunker(): Chunker {
    return this.chunker;
  }

  getEmbedder(): Embedder {
    return this.embedder;
  }

  getVectorStore(): VectorStore {
    return this.vectorStore;
  }
}