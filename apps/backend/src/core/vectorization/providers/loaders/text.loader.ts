import { Logger } from '@nestjs/common';
import { Document } from '@langchain/core/documents';
import { LoaderStrategy } from './loader.strategy';
import { Blob } from 'buffer';

export class TextLoaderStrategy implements LoaderStrategy {
  private readonly logger = new Logger(TextLoaderStrategy.name);

  // TextLoader is usually the fallback, so supports might not be strictly checked if used as default
  supports(extension: string, mimeType?: string): boolean {
    return ['txt', 'md', 'json', 'csv'].includes(extension) || (mimeType?.startsWith('text/') ?? false);
  }

  async load(blob: Blob): Promise<Document[]> {
    this.logger.log('Using Text fallback strategy');
    // Using simple buffer to string conversion for text
    // We could use LangChain's TextLoader but it often expects a file path.
    // Since we have a blob/buffer, manual creation is simpler and efficient.
    const buffer = Buffer.from(await blob.arrayBuffer());
    const content = buffer.toString('utf-8');
    return [new Document({ pageContent: content })];
  }
}
