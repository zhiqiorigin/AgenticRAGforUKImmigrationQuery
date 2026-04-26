import { BaseElementProcessor, ProcessingContext } from './base.processor';
import { TextBlock } from '../../common/types';

export class HeaderProcessor implements BaseElementProcessor {
  async toMarkdown(block: TextBlock, context?: ProcessingContext): Promise<string> {
    // 根据 metadata 中的 headerLevel 来决定标题级别
    const level = block.metadata?.headerLevel || 2;
    const prefix = '#'.repeat(Math.min(level, 6)); // 最多6级标题
    
    return `${prefix} ${block.text}`;
  }
}
