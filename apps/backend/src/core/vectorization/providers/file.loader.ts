import { Injectable, Logger, Inject } from '@nestjs/common';
import { Loader } from '../interfaces/vectorization.interface';
import type { StorageService } from '../../../features/files/storage/storage.interface';
import { Document } from '@langchain/core/documents';
import { Blob } from 'buffer';

// Loaders
import { LoaderStrategy } from './loaders/loader.strategy';
import { PdfLoaderStrategy } from './loaders/pdf.loader';
import { DocxLoaderStrategy } from './loaders/docx.loader';
import { PptxLoaderStrategy } from './loaders/pptx.loader';
import { TextLoaderStrategy } from './loaders/text.loader';

@Injectable()
export class FileLoader implements Loader {
  private readonly logger = new Logger(FileLoader.name);
  private strategies: LoaderStrategy[] = [];

  constructor(
    @Inject('STORAGE_SERVICE') private storageService: StorageService,
  ) {
    // Register strategies
    // 注册顺序决定优先级
    this.strategies = [
      new PdfLoaderStrategy(),
      new DocxLoaderStrategy(),
      new PptxLoaderStrategy(),
      new TextLoaderStrategy() // First check explicit support, fallback is handled logicly
    ];
  }

  /**
   * 从存储路径加载文本内容
   * 工厂模式 (Factory / Strategy Pattern)
   */
  async load(storagePath: string, options?: { originalName?: string; mimeType?: string }): Promise<Document[]> {
    try {
      this.logger.log(`Loading file: ${storagePath} (${options?.originalName})`);
      const buffer = await this.storageService.download(storagePath);
      
      const fileName = options?.originalName || storagePath;
      const mimeType = options?.mimeType;
      const extension = fileName.split('.').pop()?.toLowerCase() || '';

      // Create a Blob from buffer (compatible with LangChain loaders)
      const blob = new Blob([buffer]);

      // 1. Find matching strategy
      const strategy = this.strategies.find(s => s.supports(extension, mimeType));
      
      let docs: Document[] = [];

      if (strategy) {
        docs = await strategy.load(blob);
      } else {
        // Fallback to text strategy if no specific match
        // Or default TextLoaderStrategy could be designed to always support true as fallback
        this.logger.warn(`No specific loader found for ${extension}/${mimeType}, utilizing Text fallback.`);
        const textStrategy = new TextLoaderStrategy();
        docs = await textStrategy.load(blob);
      }

      // 2. 统一补充 Metadata (Decorator Pattern logic)
      return docs.map((doc, index) => {
        doc.metadata = {
          ...doc.metadata,
          source: storagePath,
          original_name: fileName,
          // 标准化 page 字段，PDFLoader 通常放在 loc.pageNumber
          page: doc.metadata.loc?.pageNumber !== undefined ? doc.metadata.loc.pageNumber : (index + 1),
          start_index: doc.metadata.loc?.lines?.from,
          end_index: doc.metadata.loc?.lines?.to,
        };
        return doc;
      });

    } catch (error) {
      this.logger.error(`Failed to load file from storage: ${storagePath}`, error);
      throw new Error(`File load error: ${error.message}`);
    }
  }
}