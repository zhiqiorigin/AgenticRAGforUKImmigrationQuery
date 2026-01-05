import { Injectable, Logger, OnModuleInit, Inject } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { PGVectorStore } from '@langchain/community/vectorstores/pgvector';
import { Document } from '@langchain/core/documents';
import type { Embedder, VectorStore, DocumentChunk, VectorSearchResult } from '../interfaces/vectorization.interface';

@Injectable()
export class PGVectorStoreProvider implements VectorStore, OnModuleInit {
  private readonly logger = new Logger(PGVectorStoreProvider.name);
  private defaultVectorStore: PGVectorStore;
  private defaultCollectionName: string;
  private storeCache: Map<string, PGVectorStore> = new Map();

  constructor(
    private configService: ConfigService,
    @Inject('Embedder') private readonly embedder: Embedder,
  ) {}

  async onModuleInit() {
    this.defaultCollectionName = this.configService.get<string>('VECTOR_COLLECTION') || 'documents';
    await this.initializeDefaultVectorStore();
  }

  private async initializeDefaultVectorStore() {
    this.defaultVectorStore = await this.getStore(this.defaultCollectionName);
    this.logger.log(`Initialized default PGVectorStore: ${this.defaultCollectionName}`);
  }

  /**
   * 获取指定集合的 VectorStore 实例
   */
  private async getStore(collectionName: string = this.defaultCollectionName): Promise<PGVectorStore> {
    const cachedStore = this.storeCache.get(collectionName);
    if (cachedStore) {
      return cachedStore;
    }

    const databaseUrl = this.configService.get<string>('DATABASE_URL') || '';
    if (!databaseUrl) {
      throw new Error('DATABASE_URL is required for PGVectorStore');
    }

    try {
      const embeddings = (this.embedder as any).getEmbeddings();
      if (!embeddings) {
        throw new Error('Embedder does not provide embeddings instance');
      }

      const store = await PGVectorStore.initialize(embeddings, {
        postgresConnectionOptions: {
          connectionString: databaseUrl,
        },
        tableName: collectionName,
        columns: {
          idColumnName: 'id',
          vectorColumnName: 'vector',
          contentColumnName: 'content',
          metadataColumnName: 'metadata',
        },
      });

      this.storeCache.set(collectionName, store);
      return store;
    } catch (error) {
      this.logger.error(`Failed to initialize PGVectorStore for collection ${collectionName}`, error);
      throw error;
    }
  }

  /**
   * 添加文档到向量存储
   */
  async addDocuments(documents: DocumentChunk[], collectionName?: string): Promise<string[]> {
    this.logger.log(`Adding ${documents.length} documents to vector store (${collectionName || 'default'})`);

    try {
      const store = await this.getStore(collectionName);
      
      // 转换 DocumentChunk 为 LangChain Document
      const langchainDocs = documents.map(chunk => new Document({
        pageContent: chunk.content,
        metadata: chunk.metadata,
        id: chunk.id,
      }));

      // 添加到向量存储
      await store.addDocuments(langchainDocs);

      this.logger.log(`Successfully added ${documents.length} documents`);
      return documents.map(doc => doc.id);
    } catch (error) {
      this.logger.error('Failed to add documents', error);
      throw error;
    }
  }

  /**
   * 相似性搜索
   */
  async similaritySearch(query: string, limit: number = 5, collectionName?: string): Promise<VectorSearchResult> {
    this.logger.log(`Vector search: ${query.substring(0, 50)}... (limit: ${limit}, collection: ${collectionName || 'default'})`);

    try {
      const store = await this.getStore(collectionName);
      
      // DEBUG: Check if table has data
      // Note: This is a raw query to verify data existence. 
      // PGVectorStore doesn't expose a simple count method easily without accessing the client.
      // We can try a simple search with a dummy vector if needed, or just trust the logs.
      // But let's log the tableName being used by the store instance if possible.
      // this.logger.debug(`Store config: ${JSON.stringify(store)}`); 

      // 使用 PGVectorStore 的相似性搜索
      const results = await store.similaritySearchWithScore(query, limit);

      this.logger.log(`Search returned ${results.length} raw results from table '${collectionName || this.defaultCollectionName}'`);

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
      this.logger.error(`Vector search failed for collection ${collectionName}`, error);
      throw error;
    }
  }

  /**
   * 删除文档
   */
  async deleteDocuments(ids: string[], collectionName?: string): Promise<void> {
    this.logger.log(`Deleting ${ids.length} documents from vector store (${collectionName || 'default'})`);

    try {
      const store = await this.getStore(collectionName);
      
      // PGVectorStore delete accepts a filter object
      // To delete by IDs, we might need to iterate or construct a filter if supported
      // The current implementation iterates
      for (const id of ids) {
        await store.delete({ filter: { id } });
      }

      this.logger.log(`Successfully deleted ${ids.length} documents`);
    } catch (error) {
      this.logger.error('Failed to delete documents', error);
      throw error;
    }
  }

  /**
   * 根据元数据删除文档
   */
  async deleteDocumentsByMetadata(filter: Record<string, any>, collectionName?: string): Promise<void> {
    this.logger.log(`Deleting documents by metadata from vector store (${collectionName || 'default'}): ${JSON.stringify(filter)}`);

    try {
      const store = await this.getStore(collectionName);
      
      // LangChain PGVectorStore delete method takes an object with filter property
      // The filter structure depends on the underlying implementation, but usually maps to metadata columns
      await store.delete({ filter });

      this.logger.log(`Successfully deleted documents matching filter`);
    } catch (error) {
      this.logger.error('Failed to delete documents by metadata', error);
      throw error;
    }
  }

  /**
   * 重新初始化向量存储（用于切换嵌入模型）
   */
  async reinitialize(): Promise<void> {
    this.logger.log('Reinitializing vector stores with new embeddings');
    this.storeCache.clear();
    await this.initializeDefaultVectorStore();
  }

  /**
   * 获取存储信息
   */
  async getStoreInfo(vectorBaseId?: string) {
    this.logger.log(`getStoreInfo called with vectorBaseId: '${vectorBaseId}'`);
    const targetCollection = vectorBaseId || this.defaultCollectionName;
    try {
      const store = await this.getStore(targetCollection);
      
      // 尝试获取文档数量
      // 注意：这里假设 PGVectorStore 内部有 client 属性，这依赖于具体实现
      // 如果没有暴露 client，可能需要其他方式获取计数
      let documentCount = 0;
      if ((store as any).client) {
         const result = await (store as any).client.query(`SELECT COUNT(*) as count FROM ${targetCollection}`);
         documentCount = parseInt(result.rows[0].count, 10);
      }

      return {
        documentCount,
        collectionName: targetCollection,
      };
    } catch (error) {
      this.logger.error('Failed to get store info', error);
      return {
        documentCount: 0,
        collectionName: targetCollection,
      };
    }
  }
}