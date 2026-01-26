import { TextBlock } from '../common/types';
import { BaseElementProcessor } from './processors/base.processor';
import { TextProcessor } from './processors/text.processor';
import { HeaderProcessor } from './processors/header.processor';

export class ElementProcessorFactory {
  static create(block: TextBlock): BaseElementProcessor {
    // 这里的 type 必须与 layout.analyzer.ts 中生成的 type 一致
    switch (block.type) {
      case 'header':
        return new HeaderProcessor();
      case 'paragraph':
      default:
        return new TextProcessor();
    }
  }
}
