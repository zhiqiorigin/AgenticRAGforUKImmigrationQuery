import { Injectable, Logger, Inject } from '@nestjs/common';
import type { VectorizationService, DocumentChunk } from '../../vectorization/interfaces/vectorization.interface';
import { RecursiveCharacterTextSplitter } from '@langchain/textsplitters';
import * as fs from 'fs/promises';

@Injectable()
export class RagDocumentService {
  private readonly logger = new Logger(RagDocumentService.name);

  constructor(
    @Inject('VectorizationService')
    private readonly vectorizationService: VectorizationService,
  ) {}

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

      // 3. 创建文档块对象，附加元数据
      const documentChunks: DocumentChunk[] = chunks.map((chunk, index) => ({
        id: `${fileId}_chunk_${index}`,
        content: chunk,
        metadata: {
          file_id: fileId,
          original_name: originalName,
          chunk_index: index,
          total_chunks: chunks.length,
          processed_at: new Date().toISOString(),
        },
      }));

      // 4. 向量化并存储
      await this.vectorizationService.addDocuments(documentChunks);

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
      // 由于新的向量化服务接口不支持按metadata删除，
      // 我们需要通过其他方式处理删除逻辑
      // 这里暂时记录警告，实际删除逻辑需要在应用层处理
      this.logger.warn(`Delete operation for file ${fileId} needs to be implemented at application level`);

      // TODO: 实现基于文件ID的向量删除
      // 这需要扩展向量化服务接口，或者在应用层维护文档ID映射

    } catch (error) {
      this.logger.error(`Failed to delete vectors for file ${fileId}:`, error);
      throw error;
    }
  }
}
