import { Logger } from '@nestjs/common';
import { Document } from '@langchain/core/documents';
import { PDFLoader } from "@langchain/community/document_loaders/fs/pdf";
import { LoaderStrategy } from './loader.strategy';
import { Blob } from 'buffer';

export class PdfLoaderStrategy implements LoaderStrategy {
  private readonly logger = new Logger(PdfLoaderStrategy.name);

  supports(extension: string, mimeType?: string): boolean {
    return extension === 'pdf' || mimeType === 'application/pdf';
  }

  async load(blob: Blob): Promise<Document[]> {
    this.logger.log('Using PDFLoader strategy');
    // splitPages: true specifically for PDF to maintain page numbers
    const loader = new PDFLoader(blob as any, { splitPages: true });
    return await loader.load();
  }
}
