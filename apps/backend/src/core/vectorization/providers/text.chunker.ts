import { Injectable, Logger } from '@nestjs/common';
import { Chunker, ChunkOptions, DocumentChunk } from '../interfaces/vectorization.interface';
import { RecursiveCharacterTextSplitter } from '@langchain/textsplitters';
import { Document } from '@langchain/core/documents';
import { v4 as uuidv4 } from 'uuid';

@Injectable()
export class TextChunker implements Chunker {
  private readonly logger = new Logger(TextChunker.name);

  /**
   * 将文本分割成块
   */
  async chunk(data: string | Document[], options: ChunkOptions = {}): Promise<DocumentChunk[]> {
    const {
      chunkSize = 1000,
      chunkOverlap = 200,
      metadata = {},
    } = options;

    const splitter = new RecursiveCharacterTextSplitter({
      chunkSize,
      chunkOverlap,
    });

    let docs: Document[] = [];

    if (typeof data === 'string') {
        const texts = await splitter.splitText(data);
        docs = texts.map(text => new Document({ pageContent: text, metadata }));
    } else {
        // 如果已经是 Documents，使用 splitDocuments
        docs = await splitter.splitDocuments(data);
        // 合并 metadata
        docs = docs.map(doc => ({
            ...doc,
            metadata: {
                ...doc.metadata,
                ...metadata
            }
        }));
    }

    this.logger.log(`Split into ${docs.length} chunks (size: ${chunkSize}, overlap: ${chunkOverlap})`);

    // 转换为 DocumentChunk 格式
    return docs.map((doc, index) => ({
      id: uuidv4(),
      content: doc.pageContent,
      metadata: doc.metadata,
    }));
  }
}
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