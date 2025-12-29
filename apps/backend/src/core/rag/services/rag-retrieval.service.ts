import { Injectable, Logger, Inject } from '@nestjs/common';
import type { VectorizationService, VectorSearchResult, DocumentChunk } from '../../vectorization/interfaces/vectorization.interface';
import { RagPromptService, PromptTemplate } from './rag-prompt.service';

@Injectable()
export class RagRetrievalService {
  private readonly logger = new Logger(RagRetrievalService.name);

  constructor(
    @Inject('VectorizationService')
    private readonly vectorizationService: VectorizationService,
    private readonly promptService: RagPromptService,
  ) {}

  /**
   * 执行RAG检索流程
   * 1. 检索相关文档
   * 2. 拼接上下文
   * 3. 构造提示
   */
  async retrieveAndBuildContext(
    question: string,
    options: {
      topK?: number;
      maxContextLength?: number;
      includeMetadata?: boolean;
    } = {}
  ): Promise<{
    context: string;
    citations: any[];
    retrievedDocs: DocumentChunk[];
    scores: number[];
  }> {
    const { topK = 3, maxContextLength = 4000, includeMetadata = true } = options;

    this.logger.log(`RAG retrieval for: ${question.substring(0, 50)}...`);

    // 1. 检索相关文档
    const searchResult: VectorSearchResult = await this.vectorizationService.similaritySearch(
      question,
      topK
    );

    this.logger.log(`Retrieved ${searchResult.documents.length} documents`);

    // 2. 拼接上下文
    const context = this.buildContext(searchResult.documents, maxContextLength);

    // 3. 构造引用信息
    const citations = includeMetadata
      ? searchResult.documents.map(doc => doc.metadata)
      : [];

    return {
      context,
      citations,
      retrievedDocs: searchResult.documents,
      scores: searchResult.scores,
    };
  }

  /**
   * 构建上下文字符串
   */
  private buildContext(documents: DocumentChunk[], maxLength: number): string {
    let context = '';
    let currentLength = 0;

    for (const doc of documents) {
      const docText = doc.content;
      const docLength = docText.length;

      // 检查添加后是否超过最大长度
      if (currentLength + docLength > maxLength) {
        // 如果是第一个文档，至少保留一部分
        if (currentLength === 0) {
          context += docText.substring(0, maxLength);
          break;
        }
        // 否则停止添加
        break;
      }

      context += docText + '\n\n';
      currentLength += docLength;
    }

    return context.trim();
  }

  /**
   * 高级检索选项
   */
  async advancedRetrieval(
    question: string,
    options: {
      topK?: number;
      scoreThreshold?: number;
      rerank?: boolean;
      diversify?: boolean;
    } = {}
  ): Promise<{
    context: string;
    citations: any[];
    retrievedDocs: DocumentChunk[];
    scores: number[];
    metadata: {
      totalRetrieved: number;
      filteredCount: number;
      contextLength: number;
    };
  }> {
    const { topK = 5, scoreThreshold = 0.0, rerank = false, diversify = false } = options;

    // 基础检索
    const searchResult = await this.vectorizationService.similaritySearch(question, topK * 2);

    let filteredDocs = searchResult.documents;
    let filteredScores = searchResult.scores;

    // 应用分数阈值过滤
    if (scoreThreshold > 0) {
      const filtered = filteredDocs
        .map((doc, index) => ({ doc, score: filteredScores[index] }))
        .filter(item => item.score >= scoreThreshold);

      filteredDocs = filtered.map(item => item.doc);
      filteredScores = filtered.map(item => item.score);
    }

    // 多样性处理（简化版：基于元数据去重）
    if (diversify) {
      const seenSources = new Set();
      const diversified: DocumentChunk[] = [];
      const diversifiedScores: number[] = [];

      for (let i = 0; i < filteredDocs.length; i++) {
        const doc = filteredDocs[i];
        const source = doc.metadata.source || doc.metadata.id;

        if (!seenSources.has(source)) {
          seenSources.add(source);
          diversified.push(doc);
          diversifiedScores.push(filteredScores[i]);

          if (diversified.length >= topK) break;
        }
      }

      filteredDocs = diversified;
      filteredScores = diversifiedScores;
    }

    // 限制最终结果数量
    if (filteredDocs.length > topK) {
      filteredDocs = filteredDocs.slice(0, topK);
      filteredScores = filteredScores.slice(0, topK);
    }

    // 构建上下文
    const context = this.buildContext(filteredDocs, 4000);
    const citations = filteredDocs.map(doc => doc.metadata);

    return {
      context,
      citations,
      retrievedDocs: filteredDocs,
      scores: filteredScores,
      metadata: {
        totalRetrieved: searchResult.documents.length,
        filteredCount: filteredDocs.length,
        contextLength: context.length,
      },
    };
  }

  /**
   * 获取检索统计信息
   */
  async getRetrievalStats(): Promise<{
    storeInfo: any;
    isHealthy: boolean;
  }> {
    try {
      const storeInfo = await this.vectorizationService.getStoreInfo();
      return {
        storeInfo,
        isHealthy: true,
      };
    } catch (error) {
      this.logger.error('Failed to get retrieval stats', error);
      return {
        storeInfo: null,
        isHealthy: false,
      };
    }
  }
}