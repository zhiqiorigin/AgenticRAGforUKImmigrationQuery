import { Document } from '@langchain/core/documents';

/**
 * 向量化服务接口
 * 负责文档向量化、向量存储和检索
 */

export interface VectorizationConfig {
  embeddingProvider: string;  // 改为string以支持更多提供商
  embeddingModel: string;
  embeddingApiKey?: string;
  embeddingBaseUrl?: string;
  vectorStoreType: string;    // 改为string以支持扩展
  collectionName: string;
  databaseUrl: string;
}

export interface DocumentChunk {
  id: string;
  content: string;
  metadata: Record<string, any>;
}

export interface VectorSearchResult {
  documents: DocumentChunk[];
  scores: number[];
}

export interface VectorizationService {
  /**
   * 添加文档到向量存储
   */
  addDocuments(documents: DocumentChunk[], collectionName?: string): Promise<string[]>;

  /**
   * 相似性搜索
   */
  similaritySearch(query: string, limit?: number, collectionName?: string): Promise<VectorSearchResult>;

  /**
   * 删除文档
   */
  deleteDocuments(ids: string[], collectionName?: string): Promise<void>;

  /**
   * 根据元数据删除文档
   */
  deleteDocumentsByMetadata(filter: Record<string, any>, collectionName?: string): Promise<void>;

  /**
   * 获取向量存储信息
   */
  getStoreInfo(collectionName?: string): Promise<{
    documentCount: number;
    collectionName: string;
  }>;

  /**
   * 处理文件：加载、切片、向量化、存储
   */
  processFile(
    filePath: string,
    fileId: string,
    originalName: string,
    chunkOptions?: ChunkOptions,
    collectionName?: string,
  ): Promise<{ chunks: DocumentChunk[]; storedIds: string[] }>;

  /**
   * 切换嵌入模型
   */
  switchEmbeddingModel(provider: string, model: string): Promise<void>;

  /**
   * 获取当前嵌入配置
   */
  getCurrentEmbeddingConfig(): {
    provider: string;
    model: string;
  };
}

// Loader 接口 - 负责读取文本
export interface Loader {
  load(filePath: string, options?: { originalName?: string; mimeType?: string }): Promise<Document[]>;
}

// Chunker 接口 - 负责文本拆分
export interface Chunker {
  chunk(data: string | Document[], options?: ChunkOptions): Promise<DocumentChunk[]>;
}

export interface ChunkOptions {
  chunkSize?: number;
  chunkOverlap?: number;
  metadata?: Record<string, any>;
}

// Embedder 接口 - 负责向量化
export interface Embedder {
  embed(texts: string[]): Promise<number[][]>;
  getDimensions(): number;
}

// Store 接口 - 负责向量存储
export interface VectorStore {
  addDocuments(documents: DocumentChunk[], collectionName?: string): Promise<string[]>;
  similaritySearch(query: string, limit?: number, collectionName?: string): Promise<VectorSearchResult>;
  deleteDocuments(ids: string[], collectionName?: string): Promise<void>;
  deleteDocumentsByMetadata(filter: Record<string, any>, collectionName?: string): Promise<void>;
  getStoreInfo(collectionName?: string): Promise<{
    documentCount: number;
    collectionName: string;
  }>;
}