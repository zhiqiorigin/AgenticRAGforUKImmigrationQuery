import { BaseElementProcessor, ProcessingContext } from './base.processor';
import { TextBlock } from '../../common/types';

export class HeaderProcessor implements BaseElementProcessor {
  async toMarkdown(block: TextBlock, context?: ProcessingContext): Promise<string> {
    // 根据 block 的某些属性（如果将来支持级别）来决定 # 的数量
    // 目前简单假设所有被标记为 header 的都是二级标题，或者根据字体大小动态判断（如果 block 中保留了这些信息）
    return `## ${block.text}`;
  }
}
