import { Injectable, Logger, OnModuleInit } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { OpenAIEmbeddings } from '@langchain/openai';
import { OllamaEmbeddings } from '@langchain/ollama';
import { Embeddings } from '@langchain/core/embeddings';
import { PGVectorStore } from '@langchain/community/vectorstores/pgvector';
import { Document } from '@langchain/core/documents';
import type { VectorizationService as IVectorizationService, VectorizationConfig, DocumentChunk, VectorSearchResult } from './interfaces/vectorization.interface';

@Injectable()
export class VectorizationService implements IVectorizationService, OnModuleInit {
  private readonly logger = new Logger(VectorizationService.name);
  private embeddings: Embeddings;
  private vectorStore: PGVectorStore;
  private config: VectorizationConfig;

  constructor(private configService: ConfigService) {}

  async onModuleInit() {
    // 从环境变量读取配置
    this.config = {
      embeddingProvider: this.configService.get<string>('EMBEDDING_PROVIDER') || 'ollama',
      embeddingModel: this.configService.get<string>('EMBEDDING_MODEL') || 'nomic-embed-text',
      embeddingApiKey: this.configService.get<string>('EMBEDDING_API_KEY'),
      embeddingBaseUrl: this.configService.get<string>('EMBEDDING_BASE_URL'),
      vectorStoreType: 'pgvector',
      collectionName: this.configService.get<string>('VECTOR_COLLECTION') || 'documents',
      databaseUrl: this.configService.get<string>('DATABASE_URL') || '',
    };

    await this.initializeEmbeddings();
    await this.initializeVectorStore();

    this.logger.log(`Vectorization service initialized: ${this.config.embeddingProvider}/${this.config.embeddingModel}`);
  }

  private async initializeEmbeddings() {
    if (this.config.embeddingProvider === 'ollama') {
      this.embeddings = new OllamaEmbeddings({
        baseUrl: this.config.embeddingBaseUrl || 'http://localhost:11434',
        model: this.config.embeddingModel,
      });
    } else {
      // Default to OpenAI
      this.embeddings = new OpenAIEmbeddings({
        openAIApiKey: this.config.embeddingApiKey,
        modelName: this.config.embeddingModel,
        configuration: {
          baseURL: this.config.embeddingBaseUrl,
        },
      });
    }
  }

  private async initializeVectorStore() {
    this.vectorStore = await PGVectorStore.initialize(
      this.embeddings,
      {
        postgresConnectionOptions: {
          connectionString: this.config.databaseUrl,
        },
        tableName: this.config.collectionName,
        columns: {
          idColumnName: 'id',
          vectorColumnName: 'vector',
          contentColumnName: 'content',
          metadataColumnName: 'metadata',
        },
      }
    );
  }

  async addDocuments(documents: DocumentChunk[]): Promise<string[]> {
    this.logger.log(`Adding ${documents.length} documents to vector store`);

    try {
      // 转换为LangChain文档格式
      const langchainDocs = documents.map(doc => new Document({
        pageContent: doc.content,
        metadata: {
          ...doc.metadata,
          id: doc.id,
        },
      }));

      const ids = await this.vectorStore.addDocuments(langchainDocs);
      this.logger.log(`Successfully added ${documents.length} documents`);
      // PGVectorStore.addDocuments returns void, so we return the input document IDs
      return documents.map(doc => doc.id);
    } catch (error) {
      this.logger.error('Failed to add documents', error);
      throw error;
    }
  }

  async similaritySearch(query: string, limit: number = 5): Promise<VectorSearchResult> {
    this.logger.log(`Vector search: ${query.substring(0, 50)}... (limit: ${limit})`);

    try {
      const results = await this.vectorStore.similaritySearchWithScore(query, limit);

      return {
        documents: results.map(([doc, score]) => ({
          id: doc.metadata.id || '',
          content: doc.pageContent,
          metadata: doc.metadata,
        })),
        scores: results.map(([doc, score]) => score),
      };
    } catch (error) {
      this.logger.error('Vector search failed', error);
      throw error;
    }
  }

  async deleteDocuments(ids: string[]): Promise<void> {
    this.logger.log(`Deleting ${ids.length} documents from vector store`);

    try {
      // PGVectorStore 的删除方法
      await this.vectorStore.delete({ ids });
      this.logger.log(`Successfully deleted ${ids.length} documents`);
    } catch (error) {
      this.logger.error('Failed to delete documents', error);
      throw error;
    }
  }

  async getStoreInfo() {
    try {
      // PGVectorStore 没有直接获取文档数量的方法
      // 这里返回基本信息，文档数量暂时设为0
      return {
        documentCount: 0, // TODO: 实现文档数量查询
        collectionName: this.config.collectionName,
      };
    } catch (error) {
      this.logger.error('Failed to get store info', error);
      return {
        documentCount: 0,
        collectionName: this.config.collectionName,
      };
    }
  }

  // 获取原始的向量存储实例（供高级使用）
  getVectorStore(): PGVectorStore {
    return this.vectorStore;
  }

  // 获取嵌入实例（供高级使用）
  getEmbeddings(): Embeddings {
    return this.embeddings;
  }
}