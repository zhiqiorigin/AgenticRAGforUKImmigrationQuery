import { Logger } from '@nestjs/common';
import { Document } from '@langchain/core/documents';
import { PPTXLoader } from "@langchain/community/document_loaders/fs/pptx";
import { LoaderStrategy } from './loader.strategy';
import { Blob } from 'buffer';

export class PptxLoaderStrategy implements LoaderStrategy {
  private readonly logger = new Logger(PptxLoaderStrategy.name);

  supports(extension: string, mimeType?: string): boolean {
    return extension === 'pptx' || mimeType === 'application/vnd.openxmlformats-officedocument.presentationml.presentation';
  }

  async load(blob: Blob): Promise<Document[]> {
    this.logger.log('Using PPTXLoader strategy');
    const loader = new PPTXLoader(blob as any);
    return await loader.load();
  }
}
