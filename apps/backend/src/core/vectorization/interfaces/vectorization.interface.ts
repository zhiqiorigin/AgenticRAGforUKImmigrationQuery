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
  addDocuments(documents: DocumentChunk[]): Promise<string[]>;

  /**
   * 相似性搜索
   */
  similaritySearch(query: string, limit?: number): Promise<VectorSearchResult>;

  /**
   * 删除文档
   */
  deleteDocuments(ids: string[]): Promise<void>;

  /**
   * 获取向量存储信息
   */
  getStoreInfo(): Promise<{
    documentCount: number;
    collectionName: string;
  }>;
}