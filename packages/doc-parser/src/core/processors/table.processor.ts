import { BaseElementProcessor, ProcessingContext } from './base.processor';
import { TextBlock } from '../../common/types';

/**
 * 表格单元格处理器
 */
export class TableProcessor implements BaseElementProcessor {
  async toMarkdown(block: TextBlock, context?: ProcessingContext): Promise<string> {
    // 简单的表格单元格处理
    // 完整的表格识别需要更复杂的逻辑（检测相邻单元格、对齐等）
    return `| ${block.text} |`;
  }
}
