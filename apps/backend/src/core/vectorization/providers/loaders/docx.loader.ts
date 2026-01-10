import { Logger } from '@nestjs/common';
import { Document } from '@langchain/core/documents';
import { DocxLoader } from "@langchain/community/document_loaders/fs/docx";
import { LoaderStrategy } from './loader.strategy';
import { Blob } from 'buffer';

export class DocxLoaderStrategy implements LoaderStrategy {
  private readonly logger = new Logger(DocxLoaderStrategy.name);

  supports(extension: string, mimeType?: string): boolean {
    return extension === 'docx' || mimeType === 'application/vnd.openxmlformats-officedocument.wordprocessingml.document';
  }

  async load(blob: Blob): Promise<Document[]> {
    this.logger.log('Using DocxLoader strategy');
    const loader = new DocxLoader(blob as any);
    return await loader.load();
  }
}
