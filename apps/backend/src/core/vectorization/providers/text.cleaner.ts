import { Injectable, Logger } from '@nestjs/common';
import { Document } from '@langchain/core/documents';

@Injectable()
export class TextCleaner {
  private readonly logger = new Logger(TextCleaner.name);

  /**
   * 清洗文档内容
   * 1. 移除控制字符
   * 2. 规范化空白
   * 3. 移除特殊不可见字符
   */
  clean(documents: Document[]): Document[] {
    // 如果没有文档，直接返回
    if (!documents || documents.length === 0) {
      return [];
    }
    
    this.logger.log(`Cleaning ${documents.length} documents...`);
    
    return documents.map(doc => {
        let content = doc.pageContent;

        if (!content) return doc;

        // 1. 去除 Null 字符和其他非打印控制字符 (保留 \n, \r, \t)
        // ASCII 0-8, 11-12, 14-31
        // eslint-disable-next-line no-control-regex
        content = content.replace(/[\x00-\x08\x0B\x0C\x0E-\x1F]/g, '');

        // 2. 规范化换行符 (Windows \r\n -> Unix \n)
        content = content.replace(/\r\n/g, '\n');

        // 3. 去除零宽空格等 Unicode 不可见字符 (Zero Width Space, etc) 和 替换字符 ()
        content = content.replace(/[\u200B-\u200D\uFEFF\uFFFD]/g, '');

        // 4. (可选) 替换连续的空白字符 (除了换行符) 为单个空格
        // 这有助于减少 token 消耗，但可能会破坏表格格式，这里暂时只处理连续空格
        // content = content.replace(/[ \t]+/g, ' '); 

        // 5. 限制连续换行符的数量 (最大 2 个)
        // 避免太多空行导致 chunk 效率低
        content = content.replace(/\n{3,}/g, '\n\n');

        // Trim 文本首尾
        content = content.trim();

        return new Document({
            pageContent: content,
            metadata: doc.metadata,
        });
    });
  }
}
