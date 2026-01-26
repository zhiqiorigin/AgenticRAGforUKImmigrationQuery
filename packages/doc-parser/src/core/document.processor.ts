import { PdfParser } from '../pdf/pdf.parser';
import { ParseOptions } from '../common/types';
import { ElementProcessorFactory } from './element-processor.factory';
import { ProcessingContext } from './processors/base.processor';

export class DocumentProcessor {
  private parser: PdfParser;

  constructor(private outputDir: string = 'output', private imagesDir: string = 'images') {
    this.parser = new PdfParser();
  }

  /**
   * 处理 PDF buffer 并返回 Markdown 字符串
   */
  async process(buffer: Buffer, options: ParseOptions = {}): Promise<string> {
    // 1. 解析 PDF 获取页面和块 (Layout Analysis)
    const pages = await this.parser.parse(buffer, options);

    let fullMarkdown = '';

    const context: ProcessingContext = {
      outputDir: this.outputDir,
      imagesDir: this.imagesDir
    };

    // 2. 遍历每一页
    for (const page of pages) {
      if (pages.length > 1) {
        fullMarkdown += `\n## Page ${page.pageNumber}\n\n`;
      }

      // 3. 转换每个块
      for (const block of page.blocks) {
        // 使用工厂获取对应的处理器
        const processor = ElementProcessorFactory.create(block);
        const mdChunk = await processor.toMarkdown(block, context);
        
        fullMarkdown += mdChunk + '\n\n';
      }
      
      fullMarkdown += '---\n\n';
    }

    return fullMarkdown;
  }
}
