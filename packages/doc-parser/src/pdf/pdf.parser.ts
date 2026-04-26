import * as pdfjsLib from 'pdfjs-dist';
import { LayoutAnalyzer } from './layout.analyzer';
import { PageContent, ParseOptions } from '../common/types';

/**
 * PDF 解析器
 * 
 * 改进点：
 * - 更准确的坐标转换
 * - 更好的字体大小提取
 * - 支持不同的PDF坐标系统
 */
export class PdfParser {
  private analyzer: LayoutAnalyzer;

  constructor() {
    this.analyzer = new LayoutAnalyzer();
  }

  /**
   * 解析 PDF 文件 buffer
   */
  async parse(buffer: Buffer, options: ParseOptions = {}): Promise<PageContent[]> {
    // 将 Buffer 转为 Uint8Array
    const uint8Array = new Uint8Array(buffer);
    
    // 加载文档
    const loadingTask = pdfjsLib.getDocument({
      data: uint8Array,
      disableFontFace: false, 
      useSystemFonts: true,
    });

    const doc = await loadingTask.promise;
    const numPages = doc.numPages;
    const result: PageContent[] = [];

    for (let i = 1; i <= numPages; i++) {
      const page = await doc.getPage(i);
      const viewport = page.getViewport({ scale: 1.0 });
      
      // 获取文本内容
      const textContent = await page.getTextContent();
      
      // 映射为内部 TextItem 格式
      const items = textContent.items.map((item: any) => {
        // PDF.js 坐标系转换
        // transform 数组: [scaleX, skewY, skewX, scaleY, translateX, translateY]
        // transform[4] = X 坐标
        // transform[5] = Y 坐标 (原点在左下角)
        
        const tx = item.transform[4];
        const ty = item.transform[5];
        
        // 提取字体大小
        // transform[0] 是 X 方向的缩放，通常等于字体大小
        // transform[3] 是 Y 方向的缩放（可能是负数）
        const scaleX = Math.abs(item.transform[0]);
        const scaleY = Math.abs(item.transform[3]);
        const fontSize = Math.max(scaleX, scaleY);
        
        // 计算文本高度（如果有 height 属性则使用，否则使用字号）
        const height = item.height || fontSize;
        
        // 坐标转换：PDF 坐标系（左下角原点）-> 屏幕坐标系（左上角原点）
        const y = viewport.height - ty - height;
        
        return {
          str: item.str,
          dir: item.dir || 'ltr',
          width: item.width || 0,
          height: height,
          fontName: item.fontName || '',
          fontSize: fontSize,
          hasEOL: item.hasEOL || false,
          x: tx,
          y: Math.max(0, y), // 确保 Y 坐标不为负
        };
      });

      // 过滤掉空白项
      const validItems = items.filter((item: any) => item.str && item.str.trim().length > 0);

      // 执行版面分析
      let blocks = [];
      if (options.analyzeLayout !== false) { // 默认开启版面分析
        blocks = this.analyzer.analyzePage(validItems, viewport.width, viewport.height);
      } else {
         // 如果不分析版面，仍然需要基本的聚类
         blocks = this.analyzer.analyzePage(validItems, viewport.width, viewport.height); 
      }

      result.push({
        pageNumber: i,
        width: viewport.width,
        height: viewport.height,
        blocks: blocks,
        rawItems: validItems // 保留原始数据用于调试
      });
    }

    return result;
  }
}
