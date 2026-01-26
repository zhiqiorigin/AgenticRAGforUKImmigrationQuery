import * as pdfjsLib from 'pdfjs-dist';
import { LayoutAnalyzer } from './layout.analyzer';
import { PageContent, ParseOptions } from '../common/types';

// 设置 worker (如果是 Node 环境，不需要 standard path，直接 require 可能会报错，通常需要指定 workerSrc)
// 在纯 Node 环境下使用 pdfjs-dist 需要引入 'pdfjs-dist/legacy/build/pdf' 或者确保 canvas 依赖
// 简单起见，我们假设是 Node.js 环境，且 pdfjs-dist 可以通过 standard import 工作。
// 为了避免 "Fake worker" warning，通常需要指向具体的 worker 文件。
// 但在 Node 环境下，如果不画图，通常不需要 canvas。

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
      // 禁用字体加载以加速（如果不关心字体名）-- 但我们需要字体名来判断 Header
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
      // 注意：pdfjs 的 transform 是 [scaleX, skewY, skewX, scaleY, tx, ty]
      // item.transform[4] is x, item.transform[5] is y (bottom-left origin usually)
      // 如果我们需要 Top-Left 坐标系，需要转换。
      
      const items = textContent.items.map((item: any) => {
        // PDF 坐标系转换
        // pdf.js 的 transform[5] 是 Y 坐标 (原点在左下角)
        // 我们要转成网页常用的 Top-Left 原点
        const tx = item.transform[4];
        const ty = item.transform[5];
        
        // 简单计算：y = viewport.height - ty
        // 注意：这只是个近似，还要考虑 font height
        
        return {
          str: item.str,
          dir: item.dir,
          width: item.width,
          height: item.height || 10,
          fontName: item.fontName,
          fontSize: item.transform[0] || item.height || 10, // Extract font size from transform matrix (Scale X)
          hasEOL: item.hasEOL,
          x: tx,
          y: viewport.height - ty - (item.height || 0), // Flip Y axis
        };
      });

      // 执行版面分析
      let blocks = [];
      if (options.analyzeLayout) {
        blocks = this.analyzer.analyzePage(items, viewport.width, viewport.height);
      } else {
         // 如果不分析，就全塞在一个大 block 里或者每行一个
         // 这里还是调用 analyzePage 但可能 options 不同，目前统一走 analyzePage
         blocks = this.analyzer.analyzePage(items, viewport.width, viewport.height); 
      }

      result.push({
        pageNumber: i,
        width: viewport.width,
        height: viewport.height,
        blocks: blocks
      });
    }

    return result;
  }
}
