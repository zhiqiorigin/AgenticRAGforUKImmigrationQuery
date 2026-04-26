import { TextBlock } from '../common/types';
import { BaseElementProcessor } from './processors/base.processor';
import { TextProcessor } from './processors/text.processor';
import { HeaderProcessor } from './processors/header.processor';
import { ListProcessor } from './processors/list.processor';
import { QuoteProcessor } from './processors/quote.processor';
import { TableProcessor } from './processors/table.processor';

export class ElementProcessorFactory {
  static create(block: TextBlock): BaseElementProcessor {
    // 根据块的类型选择合适的处理器
    switch (block.type) {
      case 'header':
        return new HeaderProcessor();
      case 'list':
        return new ListProcessor();
      case 'quote':
        return new QuoteProcessor();
      case 'table_cell':
        return new TableProcessor();
      case 'paragraph':
      default:
        return new TextProcessor();
    }
  }
}
