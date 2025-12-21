import { Injectable, Logger } from '@nestjs/common';
import { RagVectorService } from './rag-vector.service';
import { Document } from '@langchain/core/documents';
import { RecursiveCharacterTextSplitter } from '@langchain/textsplitters';
import * as fs from 'fs/promises';

@Injectable()
export class RagDocumentService {
  private readonly logger = new Logger(RagDocumentService.name);

  constructor(private readonly vectorService: RagVectorService) {}

  /**
   * 处理上传的文件：读取、切片、向量化
   */
  async processFile(
    fileId: string,
    filePath: string,
    originalName: string,
  ): Promise<number> {
    this.logger.log(`Processing file: ${originalName} (${fileId})`);

    try {
      // 1. 读取文件内容
      const content = await this.loadFileContent(filePath);

      // 2. 文本切片
      const chunks = await this.splitText(content);
      this.logger.log(`Split into ${chunks.length} chunks`);

      // 3. 创建 Document 对象，附加元数据
      const documents = chunks.map((chunk, index) =>
        new Document({
          pageContent: chunk,
          metadata: {
            file_id: fileId,
            original_name: originalName,
            chunk_index: index,
            total_chunks: chunks.length,
          },
        }),
      );

      // 4. 向量化并存储
      await this.vectorService.addDocuments(documents);

      this.logger.log(`Successfully processed ${chunks.length} chunks for file ${fileId}`);
      return chunks.length;
    } catch (error) {
      this.logger.error(`Failed to process file ${fileId}:`, error);
      throw error;
    }
  }

  /**
   * 读取文件内容
   * TODO: 后续可以根据 MIME 类型使用不同的 Loader (PDFLoader, DocxLoader 等)
   */
  private async loadFileContent(filePath: string): Promise<string> {
    try {
      const buffer = await fs.readFile(filePath);
      return buffer.toString('utf-8');
    } catch (error) {
      this.logger.error(`Failed to read file: ${filePath}`, error);
      throw new Error(`File read error: ${error.message}`);
    }
  }

  /**
   * 文本切片
   */
  private async splitText(text: string): Promise<string[]> {
    const splitter = new RecursiveCharacterTextSplitter({
      chunkSize: 1000, // 每块 1000 字符
      chunkOverlap: 200, // 重叠 200 字符，保持上下文连贯
    });

    const chunks = await splitter.splitText(text);
    return chunks;
  }

  /**
   * 删除文件相关的所有向量
   */
  async deleteFileVectors(fileId: string): Promise<void> {
    this.logger.log(`Deleting vectors for file: ${fileId}`);
    
    try {
      const vectorStore = await this.vectorService.getVectorStore();
      
      // PGVectorStore 支持通过 filter 删除
      // 注意：这里需要直接操作数据库，因为 LangChain 没有提供 deleteByMetadata 方法
      // 我们需要通过底层的 PostgreSQL 连接删除
      await this.deleteVectorsByFileId(fileId);
      
      this.logger.log(`Successfully deleted vectors for file: ${fileId}`);
    } catch (error) {
      this.logger.error(`Failed to delete vectors for file ${fileId}:`, error);
      throw error;
    }
  }

  /**
   * 通过 SQL 删除向量（因为 LangChain 没有提供按 metadata 删除的方法）
   */
  private async deleteVectorsByFileId(fileId: string): Promise<void> {
    const vectorStore = await this.vectorService.getVectorStore();
    
    // 获取底层的 PostgreSQL 连接
    // @ts-ignore - 访问私有属性
    const pool = vectorStore.pool;
    
    if (pool) {
      await pool.query(
        `DELETE FROM langchain_pg_embedding WHERE metadata->>'file_id' = $1`,
        [fileId]
      );
    } else {
      this.logger.warn('Cannot access database pool for vector deletion');
    }
  }
}
