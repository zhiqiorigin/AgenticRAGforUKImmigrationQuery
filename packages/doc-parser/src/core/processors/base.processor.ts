import { TextBlock } from '../../common/types';

export interface BaseElementProcessor {
  /**
   * 将文档块转换为 Markdown 格式
   * @param block 文档块
   * @param context 处理上下文（例如输出目录等）
   */
  toMarkdown(block: TextBlock, context?: ProcessingContext): Promise<string>;
}

export interface ProcessingContext {
  outputDir?: string;
  imagesDir?: string;
}
