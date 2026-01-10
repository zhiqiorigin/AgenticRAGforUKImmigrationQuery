import { Document } from '@langchain/core/documents';
import { Blob } from 'buffer';

export interface LoaderStrategy {
  /**
   * 判断是否支持该文件格式
   */
  supports(extension: string, mimeType?: string): boolean;

  /**
   * 加载并解析文件
   */
  load(blob: Blob, options?: any): Promise<Document[]>;
}
