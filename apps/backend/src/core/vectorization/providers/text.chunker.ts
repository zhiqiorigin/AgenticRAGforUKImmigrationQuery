import { Injectable, Logger } from '@nestjs/common';
import { Chunker, ChunkOptions, DocumentChunk } from '../interfaces/vectorization.interface';
import { RecursiveCharacterTextSplitter } from '@langchain/textsplitters';

@Injectable()
export class TextChunker implements Chunker {
  private readonly logger = new Logger(TextChunker.name);

  /**
   * 将文本分割成块
   */
  async chunk(text: string, options: ChunkOptions = {}): Promise<DocumentChunk[]> {
    const {
      chunkSize = 1000,
      chunkOverlap = 200,
      metadata = {},
    } = options;

    const splitter = new RecursiveCharacterTextSplitter({
      chunkSize,
      chunkOverlap,
    });

    const chunks = await splitter.splitText(text);

    this.logger.log(`Split text into ${chunks.length} chunks (size: ${chunkSize}, overlap: ${chunkOverlap})`);

    // 转换为 DocumentChunk 格式
    return chunks.map((chunk, index) => ({
      id: `chunk_${Date.now()}_${index}`,
      content: chunk,
      metadata: {
        ...metadata,
        chunk_index: index,
        total_chunks: chunks.length,
        chunk_size: chunkSize,
        chunk_overlap: chunkOverlap,
        processed_at: new Date().toISOString(),
      },
    }));
  }
}