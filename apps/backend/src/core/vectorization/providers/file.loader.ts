import { Injectable, Logger, Inject } from '@nestjs/common';
import { Loader } from '../interfaces/vectorization.interface';
import type { StorageService } from '../../../features/files/storage/storage.interface';
import pdfParse = require('pdf-parse');

@Injectable()
export class FileLoader implements Loader {
  private readonly logger = new Logger(FileLoader.name);

  constructor(
    @Inject('STORAGE_SERVICE') private storageService: StorageService,
  ) {}

  /**
   * 从存储路径加载文本内容
   * 支持本地存储和云存储
   */
  async load(storagePath: string, options?: { originalName?: string; mimeType?: string }): Promise<string> {
    try {
      const buffer = await this.storageService.download(storagePath);
      
      // Check if PDF
      const isPdf = storagePath.toLowerCase().endsWith('.pdf') || 
                    options?.originalName?.toLowerCase().endsWith('.pdf') ||
                    options?.mimeType === 'application/pdf';

      if (isPdf) {
        this.logger.log(`Parsing PDF file: ${options?.originalName || storagePath}`);
        try {
          // pdf-parse library export usage
          const data = await pdfParse(buffer);
          this.logger.log(`Extracted ${data.text.length} characters from PDF`);
          return data.text;
        } catch (pdfError) {
          this.logger.error('Failed to parse PDF', pdfError);
          throw new Error(`PDF parse error: ${pdfError.message}`);
        }
      }

      const content = buffer.toString('utf-8');
      this.logger.log(`Loaded file from storage: ${storagePath} (${content.length} characters)`);
      return content;
    } catch (error) {
      this.logger.error(`Failed to load file from storage: ${storagePath}`, error);
      throw new Error(`File load error: ${error.message}`);
    }
  }
}