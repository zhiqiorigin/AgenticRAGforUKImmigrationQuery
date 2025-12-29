import { Injectable, Logger, OnModuleInit, Inject } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { PGVectorStore } from '@langchain/community/vectorstores/pgvector';
import { Document } from '@langchain/core/documents';
import type { Embedder, VectorStore, DocumentChunk, VectorSearchResult } from '../interfaces/vectorization.interface';

@Injectable()
export class PGVectorStoreProvider implements VectorStore, OnModuleInit {
  private readonly logger = new Logger(PGVectorStoreProvider.name);
  private vectorStore: PGVectorStore;
  private collectionName: string;

  constructor(
    private configService: ConfigService,
    @Inject('Embedder') private readonly embedder: Embedder,
  ) {}

  async onModuleInit() {
    this.collectionName = this.configService.get<string>('VECTOR_COLLECTION') || 'documents';
    await this.initializeVectorStore();
  }

  private async initializeVectorStore() {
    const databaseUrl = this.configService.get<string>('DATABASE_URL') || '';

    if (!databaseUrl) {
      throw new Error('DATABASE_URL is required for PGVectorStore');
    }

    try {
      // 获取 embedder 的 embeddings 实例
      const embeddings = (this.embedder as any).getEmbeddings();
      if (!embeddings) {
        throw new Error('Embedder does not provide embeddings instance');
      }

      // 调试：检查当前使用的嵌入模型
      const currentModel = (this.embedder as any).getCurrentModel();
      this.logger.log(`Initializing PGVectorStore with embedder: ${currentModel.provider}/${currentModel.model}`);

      // 初始化 PGVectorStore
      this.vectorStore = await PGVectorStore.initialize(embeddings, {
        postgresConnectionOptions: {
          connectionString: databaseUrl,
        },
        tableName: this.collectionName,
        columns: {
          idColumnName: 'id',
          vectorColumnName: 'vector',
          contentColumnName: 'content',
          metadataColumnName: 'metadata',
        },
      });

      this.logger.log(`Initialized PGVectorStore: ${this.collectionName}`);
    } catch (error) {
      this.logger.error('Failed to initialize PGVectorStore', error);
      throw error;
    }
  }

  /**
   * 添加文档到向量存储
   */
  async addDocuments(documents: DocumentChunk[]): Promise<string[]> {
    this.logger.log(`Adding ${documents.length} documents to vector store`);

    try {
      // 转换 DocumentChunk 为 LangChain Document
      const langchainDocs = documents.map(chunk => new Document({
        pageContent: chunk.content,
        metadata: chunk.metadata,
        id: chunk.id,
      }));

      // 添加到向量存储
      const addedDocs = await this.vectorStore.addDocuments(langchainDocs);

      this.logger.log(`Successfully added ${documents.length} documents`);
      // PGVectorStore.addDocuments 可能不返回ID，我们使用输入的ID
      return documents.map(doc => doc.id);
    } catch (error) {
      this.logger.error('Failed to add documents', error);
      throw error;
    }
  }

  /**
   * 相似性搜索
   */
  async similaritySearch(query: string, limit: number = 5): Promise<VectorSearchResult> {
    this.logger.log(`Vector search: ${query.substring(0, 50)}... (limit: ${limit})`);

    try {
      // 使用 PGVectorStore 的相似性搜索
      const results = await this.vectorStore.similaritySearchWithScore(query, limit);

      // 转换结果格式
      const documents: DocumentChunk[] = results.map(([doc, score]) => ({
        id: doc.id || `search_${Date.now()}_${Math.random()}`,
        content: doc.pageContent,
        metadata: doc.metadata as Record<string, any>,
      }));

      const scores = results.map(([doc, score]) => score);

      this.logger.log(`Found ${documents.length} similar documents`);
      return {
        documents,
        scores,
      };
    } catch (error) {
      this.logger.error('Vector search failed', error);
      throw error;
    }
  }

  /**
   * 删除文档
   */
  async deleteDocuments(ids: string[]): Promise<void> {
    this.logger.log(`Deleting ${ids.length} documents from vector store`);

    try {
      // PGVectorStore 通常通过元数据过滤来删除
      // 这里我们使用 id 作为过滤条件
      for (const id of ids) {
        await this.vectorStore.delete({ filter: { id } });
      }

      this.logger.log(`Successfully deleted ${ids.length} documents`);
    } catch (error) {
      this.logger.error('Failed to delete documents', error);
      throw error;
    }
  }

  /**
   * 重新初始化向量存储（用于切换嵌入模型）
   */
  async reinitialize(): Promise<void> {
    this.logger.log('Reinitializing vector store with new embeddings');
    await this.initializeVectorStore();
  }

  /**
   * 获取存储信息
   */
  async getStoreInfo() {
    try {
      // 尝试获取文档数量（如果 PGVectorStore 提供此方法）
      let documentCount = 0;
      if (typeof (this.vectorStore as any).getDocumentCount === 'function') {
        documentCount = await (this.vectorStore as any).getDocumentCount();
      }

      return {
        documentCount,
        collectionName: this.collectionName,
      };
    } catch (error) {
      this.logger.error('Failed to get store info', error);
      return {
        documentCount: 0,
        collectionName: this.collectionName,
      };
    }
  }
}