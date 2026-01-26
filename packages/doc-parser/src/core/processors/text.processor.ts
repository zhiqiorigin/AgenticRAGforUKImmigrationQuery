import { BaseElementProcessor, ProcessingContext } from './base.processor';
import { TextBlock } from '../../common/types';

export class TextProcessor implements BaseElementProcessor {
  async toMarkdown(block: TextBlock, context?: ProcessingContext): Promise<string> {
    // 简单的文本处理，保留换行
    return block.text;
  }
}
