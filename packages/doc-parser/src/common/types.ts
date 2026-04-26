export interface BoundingBox {
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface TextItem extends BoundingBox {
  str: string;
  dir?: string; // writing direction: ltr, rtl
  fontName?: string;
  fontSize?: number;
  hasEOL?: boolean; // End of Line flag
}

/**
 * 代表解析后的一个文本块 (可能是一个段落，一个标题，或者一个表格单元格)
 */
export interface TextBlock extends BoundingBox {
  lines: TextItem[][]; // 该块包含的多行文本
  text: string;        // 聚合后的纯文本
  type: 'paragraph' | 'header' | 'footer' | 'table_cell' | 'list' | 'quote' | 'unknown';
  columnIndex?: number; // 0 = left, 1 = right (for multi-column layouts)
  metadata?: {
    avgFontSize?: number;
    lineCount?: number;
    headerLevel?: number; // 1, 2, 3 等
    [key: string]: any; // 扩展字段
  };
}

export interface PageContent {
  pageNumber: number;
  width: number;
  height: number;
  blocks: TextBlock[]; // 经过版面重排后的有序块
  rawItems?: TextItem[]; // (可选) 原始的未处理元素，用于调试
}

export interface ParseOptions {
  includeImages?: boolean; // TODO: handle images
  analyzeLayout?: boolean; // whether to perform column detection
}
