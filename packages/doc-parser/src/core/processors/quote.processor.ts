import { BaseElementProcessor, ProcessingContext } from './base.processor';
import { TextBlock } from '../../common/types';

/**
 * 引用/摘要处理器
 */
export class QuoteProcessor implements BaseElementProcessor {
  async toMarkdown(block: TextBlock, context?: ProcessingContext): Promise<string> {
    // 将每一行转换为引用格式
    const lines = block.text.split('\n');
    return lines.map(line => `> ${line}`).join('\n');
  }
}
