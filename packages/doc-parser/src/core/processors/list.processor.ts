import { BaseElementProcessor, ProcessingContext } from './base.processor';
import { TextBlock } from '../../common/types';

/**
 * 列表处理器
 * 处理有序和无序列表
 */
export class ListProcessor implements BaseElementProcessor {
  async toMarkdown(block: TextBlock, context?: ProcessingContext): Promise<string> {
    // 检测列表项的类型
    const text = block.text;
    const lines = text.split('\n');
    
    const result: string[] = [];
    
    for (const line of lines) {
      const trimmed = line.trim();
      if (!trimmed) continue;
      
      // 检测已有的列表标记
      if (/^[\d]+\./.test(trimmed)) {
        // 有序列表
        result.push(trimmed);
      } else if (/^[•\-\*]/.test(trimmed)) {
        // 无序列表
        result.push(trimmed);
      } else {
        // 添加默认列表标记
        result.push(`- ${trimmed}`);
      }
    }
    
    return result.join('\n');
  }
}
