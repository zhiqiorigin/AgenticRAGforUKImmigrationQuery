import { TextItem, TextBlock, PageContent, BoundingBox } from '../common/types';

/**
 * 版面分析引擎 - 增强版
 * 
 * 核心功能：
 * 1. 智能行聚合 (Smart Line Clustering)
 * 2. 自适应栏检测 (Adaptive Column Detection) - 支持混合布局
 * 3. 阅读顺序重排 (Reading Order Sorting)
 * 4. 元素类型识别 (Element Type Classification)
 * 
 * 改进点：
 * - 支持复杂论文布局（标题/摘要单栏 + 正文双栏）
 * - 更智能的段落分割
 * - 更准确的标题识别
 * - 支持多级标题
 */

interface PageStatistics {
  baseFontSize: number;
  baseLineHeight: number;
  totalItems: number;
}

interface ColumnInfo {
  isTwoColumn: boolean;
  splitX: number | null;
}

interface VerticalRegion {
  startY: number;
  endY: number;
  items: TextItem[];
}

export class LayoutAnalyzer {
  
  // 配置参数
  private readonly CONFIG = {
    // 页眉页脚检测
    HEADER_THRESHOLD: 0.08,   // 顶部 8% 区域
    FOOTER_THRESHOLD: 0.92,   // 底部 8% 区域
    MIN_FONT_SIZE: 6,          // 最小有效字号
    
    // 分栏检测
    COLUMN_SEARCH_START: 0.25, // 搜索区域起始 25%
    COLUMN_SEARCH_END: 0.75,   // 搜索区域结束 75%
    MIN_GAP_WIDTH: 8,          // 最小间隙宽度
    GAP_DENSITY_FACTOR: 2.5,   // 间隙两侧密度倍数
    WIDE_ELEMENT_THRESHOLD: 0.65, // 宽元素阈值（判断是否通栏）
    
    // 行聚类
    Y_TOLERANCE: 4,            // Y轴容差（像素）
    
    // 段落分割
    PARAGRAPH_GAP_RATIO: 1.5,  // 段落间距比例
    
    // 标题识别
    HEADER_FONT_RATIO: 1.15,   // 标题字号比例
    HEADER_MAX_LINES: 4,       // 标题最大行数
    LARGE_HEADER_FONT_RATIO: 1.4, // 大标题字号比例
  };
  
  /**
   * 主入口：分析页面并返回结构化的文本块
   * 
   * 改进的分析流程（支持垂直分区混合布局）：
   * 1. 预处理：过滤噪声和页眉页脚
   * 2. 统计分析：计算基准字号
   * 3. 垂直分区：将页面按Y轴分成多个区域
   * 4. 每个区域独立检测分栏
   * 5. 分区域处理：单栏/双栏分别聚类
   * 6. 语义分析：识别标题、段落等元素类型
   */
  public analyzePage(items: TextItem[], pageWidth: number, pageHeight: number): TextBlock[] {
    if (!items || items.length === 0) return [];

    // === 1. 预处理阶段 ===
    const validItems = this.filterArtifacts(items, pageHeight);
    if (validItems.length === 0) return [];

    // === 2. 统计分析阶段 ===
    const stats = this.analyzePageStatistics(validItems);

    // === 3. 垂直分区 - 关键改进！===
    const regions = this.segmentPageVertically(validItems, pageWidth, pageHeight);
    
    let blocks: TextBlock[] = [];

    // === 4. 对每个区域独立处理 ===
    for (const region of regions) {
      const regionBlocks = this.processRegion(region, stats, pageWidth, pageHeight);
      blocks.push(...regionBlocks);
    }

    // === 5. 智能识别页脚元素 ===
    // 策略：找出页面底部30%区域中，字号小于平均值的块
    const headerBlocks: TextBlock[] = [];
    const contentBlocks: TextBlock[] = [];
    const footerBlocks: TextBlock[] = [];
    
    // 计算页面中位Y值（用于判断上下部分）
    const sortedByY = [...blocks].sort((a, b) => a.y - b.y);
    const medianY = sortedByY[Math.floor(sortedByY.length / 2)]?.y || pageHeight / 2;
    
    blocks.forEach(block => {
      const relativeY = block.y / pageHeight;
      const metadata = block.metadata || {};
      const avgFontSize = metadata.avgFontSize || stats.baseFontSize;
      
      // 页眉：顶部12%
      if (relativeY < 0.12) {
        block.columnIndex = -1;
        headerBlocks.push(block);
      }
      // 页脚候选：底部40% + 字号小于正文85%
      else if (block.y > medianY && avgFontSize < stats.baseFontSize * 0.85) {
        block.columnIndex = 99;
        footerBlocks.push(block);
      }
      // 正文
      else {
        contentBlocks.push(block);
      }
    });

    // === 6. 最终排序 ===
    // 页眉按Y排序
    headerBlocks.sort((a, b) => a.y - b.y);
    
    // 正文按栏索引和Y坐标排序
    contentBlocks.sort((a, b) => {
      const colA = a.columnIndex || 0;
      const colB = b.columnIndex || 0;
      
      if (colA !== colB) {
        return colA - colB;
      }
      return a.y - b.y;
    });
    
    // 页脚按Y排序
    footerBlocks.sort((a, b) => a.y - b.y);
    
    // 组合：页眉 → 正文 → 页脚
    blocks = [...headerBlocks, ...contentBlocks, ...footerBlocks];

    return blocks;
  }

  /**
   * 垂直分区：将页面按内容特征分成多个区域
   * 每个区域可能有不同的栏数（单栏/双栏）
   * 
   * 策略：
   * 1. 检测大间隙（段落间距远大于行间距）
   * 2. 检测宽度变化（通栏 vs 窄栏）
   * 3. 检测字号变化（标题 vs 正文）
   */
  private segmentPageVertically(items: TextItem[], pageWidth: number, pageHeight: number): VerticalRegion[] {
    if (items.length === 0) return [];

    // 按Y坐标排序
    const sorted = [...items].sort((a, b) => a.y - b.y);
    
    // 先聚类成行，便于分析
    const lines = this.clusterItemsIntoLines(sorted);
    
    const regions: VerticalRegion[] = [];
    let currentRegionLines: TextItem[][] = [];
    let currentRegionItems: TextItem[] = [];
    let regionStartY = lines[0][0].y;
    let lastLineY = lines[0][0].y;
    let lastLineHeight = Math.max(...lines[0].map(i => i.height));

    for (let i = 0; i < lines.length; i++) {
      const line = lines[i];
      const lineY = line[0].y;
      const lineHeight = Math.max(...line.map(item => item.height));
      const lineWidth = Math.max(...line.map(item => item.x + item.width)) - Math.min(...line.map(item => item.x));
      
      const gap = lineY - (lastLineY + lastLineHeight);
      
      // 判断是否应该分割区域
      let shouldSplit = false;
      
      // 条件1: 大间隙（超过3倍行高）
      const avgLineHeight = (lineHeight + lastLineHeight) / 2;
      if (gap > avgLineHeight * 3) {
        shouldSplit = true;
      }
      
      // 条件2: 宽度显著变化（从窄变宽或从宽变窄）
      if (i > 0) {
        const prevLine = lines[i - 1];
        const prevLineWidth = Math.max(...prevLine.map(item => item.x + item.width)) - Math.min(...prevLine.map(item => item.x));
        
        const widthChange = Math.abs(lineWidth - prevLineWidth);
        const avgWidth = (lineWidth + prevLineWidth) / 2;
        
        // 宽度变化超过40%
        if (widthChange > avgWidth * 0.4 && gap > avgLineHeight * 1.5) {
          shouldSplit = true;
        }
      }
      
      if (shouldSplit && currentRegionLines.length > 0) {
        // 保存当前区域
        regions.push({
          startY: regionStartY,
          endY: lastLineY + lastLineHeight,
          items: currentRegionItems
        });
        
        // 开始新区域
        currentRegionLines = [line];
        currentRegionItems = [...line];
        regionStartY = lineY;
      } else {
        currentRegionLines.push(line);
        currentRegionItems.push(...line);
      }
      
      lastLineY = lineY;
      lastLineHeight = lineHeight;
    }

    // 保存最后一个区域
    if (currentRegionLines.length > 0) {
      regions.push({
        startY: regionStartY,
        endY: lastLineY + lastLineHeight,
        items: currentRegionItems
      });
    }

    // 调试信息
    if (regions.length > 1) {
      console.log(`[Layout] 检测到 ${regions.length} 个垂直区域:`);
      regions.forEach((r, i) => {
        const narrowItems = r.items.filter(item => item.width < pageWidth * 0.65);
        const wideItems = r.items.filter(item => item.width >= pageWidth * 0.65);
        console.log(`  区域 ${i + 1}: Y=${r.startY.toFixed(0)}-${r.endY.toFixed(0)}, 元素数=${r.items.length}, 窄元素=${narrowItems.length}, 宽元素=${wideItems.length}`);
      });
    }

    return regions;
  }

  /**
   * 处理单个垂直区域
   */
  private processRegion(region: VerticalRegion, stats: PageStatistics, pageWidth: number, pageHeight: number): TextBlock[] {
    const items = region.items;
    
    // 检测此区域的分栏情况
    const columnInfo = this.detectColumns(items, pageWidth);
    
    let blocks: TextBlock[] = [];

    if (columnInfo.isTwoColumn && columnInfo.splitX !== null) {
      // 双栏处理
      console.log(`  → 检测为双栏布局，分割线 X=${columnInfo.splitX.toFixed(1)}`);
      
      const { leftItems, rightItems, wideItems } = this.splitItemsByColumn(
        items, 
        columnInfo.splitX, 
        pageWidth
      );

      const leftBlocks = this.processColumn(leftItems, stats, 0);
      const rightBlocks = this.processColumn(rightItems, stats, 1);
      const wideBlocks = this.processColumn(wideItems, stats, 2); // columnIndex=2 表示通栏
      
      console.log(`  → 左栏 ${leftBlocks.length} 块, 右栏 ${rightBlocks.length} 块, 通栏 ${wideBlocks.length} 块`);
      
      // 收集所有块（全局排序会在analyze方法中完成）
      blocks = [...leftBlocks, ...rightBlocks, ...wideBlocks];

    } else {
      // 单栏处理
      console.log(`  → 检测为单栏布局`);
      blocks = this.processColumn(items, stats, 0);
      console.log(`  → 生成 ${blocks.length} 块`);
    }

    return blocks;
  }

  /**
   * 统计分析：计算页面的统计特征
   */
  private analyzePageStatistics(items: TextItem[]): PageStatistics {
    const fontSizes: number[] = [];
    const lineHeights: number[] = [];
    
    for (const item of items) {
      if (item.fontSize && item.fontSize > 0) {
        fontSizes.push(item.fontSize);
      }
      if (item.height && item.height > 0) {
        lineHeights.push(item.height);
      }
    }

    // 计算众数（最常见的字号）
    const baseFontSize = this.calculateMode(fontSizes) || 10;
    const baseLineHeight = this.calculateMode(lineHeights) || 12;

    return {
      baseFontSize,
      baseLineHeight,
      totalItems: items.length
    };
  }

  /**
   * 计算数组的众数
   */
  private calculateMode(values: number[]): number {
    if (values.length === 0) return 0;
    
    const frequency: Record<number, number> = {};
    for (const val of values) {
      const rounded = Math.round(val);
      frequency[rounded] = (frequency[rounded] || 0) + 1;
    }

    let mode = 0;
    let maxFreq = 0;
    for (const [valStr, freq] of Object.entries(frequency)) {
      if (freq > maxFreq) {
        maxFreq = freq;
        mode = Number(valStr);
      }
    }

    return mode;
  }

  /**
   * 检测栏布局
   * 返回分栏信息
   */
  private detectColumns(items: TextItem[], pageWidth: number): ColumnInfo {
    // 先过滤出窄元素用于检测
    // 宽元素（通栏）会干扰分栏检测
    const narrowItems = items.filter(
      item => item.width <= pageWidth * this.CONFIG.WIDE_ELEMENT_THRESHOLD
    );

    // 如果窄元素太少，说明基本都是通栏，判定为单栏
    if (narrowItems.length < items.length * 0.1) {
      return { isTwoColumn: false, splitX: null };
    }

    const splitX = this.findColumnSplit(narrowItems, pageWidth);
    
    return {
      isTwoColumn: splitX !== null,
      splitX: splitX
    };
  }

  /**
   * 将items按分栏线分割成左右两部分
   * 通栏元素单独处理
   */
  private splitItemsByColumn(
    items: TextItem[], 
    splitX: number, 
    pageWidth: number
  ): { leftItems: TextItem[], rightItems: TextItem[], wideItems: TextItem[] } {
    const leftItems: TextItem[] = [];
    const rightItems: TextItem[] = [];
    const wideItems: TextItem[] = []; // 通栏元素
    const BUFFER = 5;

    for (const item of items) {
      const itemLeft = item.x;
      const itemRight = item.x + item.width;
      const itemCenter = item.x + item.width / 2;
      
      // 判断是否横跨分割线
      const spansAcross = (itemLeft < splitX - BUFFER) && (itemRight > splitX + BUFFER);
      
      if (spansAcross) {
        // 如果宽度很大（通栏），单独归类
        if (item.width > pageWidth * 0.85) {
          wideItems.push(item);
        } else {
          // 按中心点分配
          if (itemCenter < splitX) {
            leftItems.push(item);
          } else {
            rightItems.push(item);
          }
        }
      } else {
        // 不横跨，按中心点分配
        if (itemCenter < splitX) {
          leftItems.push(item);
        } else {
          rightItems.push(item);
        }
      }
    }

    return { leftItems, rightItems, wideItems };
  }

  /**
   * 处理单个栏的内容
   */
  private processColumn(
    items: TextItem[], 
    stats: PageStatistics, 
    columnIndex: number
  ): TextBlock[] {
    if (items.length === 0) return [];

    // 1. 聚类成行
    const lines = this.clusterItemsIntoLines(items);
    
    // 2. 聚类成块
    const blocks = this.clusterLinesIntoBlocks(lines, stats);
    
    // 3. 设置栏索引
    blocks.forEach(block => block.columnIndex = columnIndex);
    
    // 4. 元素类型分类
    this.classifyBlocks(blocks, stats);
    
    return blocks;
  }

  /**
   * 过滤噪声和页眉页脚
   */
  private filterArtifacts(items: TextItem[], pageHeight: number): TextItem[] {
    return items.filter(item => {
      // 1. 过滤空字符串
      if (!item.str || item.str.trim().length === 0) return false;

      const fontSize = item.fontSize || 12;

      // 2. 过滤过小字号（可能是噪声）
      if (fontSize < this.CONFIG.MIN_FONT_SIZE) return false;

      // 3. 页眉检测 (顶部区域)
      if (item.y < pageHeight * this.CONFIG.HEADER_THRESHOLD) {
         // 只保留较大字号的内容（可能是标题）
         if (fontSize < 11) {
             return false; 
         }
      }

      // 4. 页脚检测 (底部区域)
      if (item.y > pageHeight * this.CONFIG.FOOTER_THRESHOLD) {
         // 页脚通常是小字号
         if (fontSize < 11) {
            return false;
         }
      }

      return true;
    });
  }

  /**
   * 自动寻找最佳的列分割线
   * 
   * 改进算法：
   * 1. 高分辨率X轴投影
   * 2. 自适应阈值检测
   * 3. 间隙有效性验证
   */
  private findColumnSplit(items: TextItem[], width: number): number | null {
    if (items.length === 0) return null;

    // 1. 构建X轴投影直方图
    const binCount = Math.ceil(width);
    const histogram = new Array(binCount).fill(0);

    for (const item of items) {
        // 过滤极小元素
        if (item.height < 2 || item.width < 2) continue;

        const start = Math.floor(Math.max(0, item.x));
        const end = Math.floor(Math.min(binCount - 1, item.x + item.width));
        
        for (let i = start; i <= end; i++) {
            histogram[i]++;
        }
    }

    // 2. 在中心区域寻找间隙
    const searchStart = Math.floor(width * this.CONFIG.COLUMN_SEARCH_START);
    const searchEnd = Math.floor(width * this.CONFIG.COLUMN_SEARCH_END);

    // 找出最小密度
    let minDensity = Infinity;
    for (let i = searchStart; i <= searchEnd; i++) {
        if (histogram[i] < minDensity) minDensity = histogram[i];
    }
    
    // 自适应阈值：允许一定的噪声
    const tolerance = Math.max(1, items.length * 0.005);
    const gapThreshold = minDensity + tolerance;
    
    // 3. 寻找最宽的间隙
    let bestGapCenter = -1;
    let bestGapWidth = 0;
    let currentGapStart = -1;
    
    for (let i = searchStart; i <= searchEnd; i++) {
        if (histogram[i] <= gapThreshold) {
            if (currentGapStart === -1) currentGapStart = i;
        } else {
            if (currentGapStart !== -1) {
                const gapW = i - currentGapStart;
                if (gapW > bestGapWidth) {
                    bestGapWidth = gapW;
                    bestGapCenter = currentGapStart + gapW / 2;
                }
                currentGapStart = -1;
            }
        }
    }
    
    // 处理尾部间隙
    if (currentGapStart !== -1) {
        const gapW = (searchEnd + 1) - currentGapStart;
        if (gapW > bestGapWidth) {
            bestGapWidth = gapW;
            bestGapCenter = currentGapStart + gapW / 2;
        }
    }
    
    // 4. 验证间隙有效性
    if (bestGapCenter !== -1 && bestGapWidth > this.CONFIG.MIN_GAP_WIDTH) {
         // 检查两侧密度
         const leftDensity = this.getAverageDensity(
           histogram, 
           bestGapCenter - bestGapWidth/2 - 50, 
           bestGapCenter - bestGapWidth/2
         );
         const rightDensity = this.getAverageDensity(
           histogram, 
           bestGapCenter + bestGapWidth/2, 
           bestGapCenter + bestGapWidth/2 + 50
         );
         
         // 两侧密度必须显著高于间隙
         if (leftDensity > gapThreshold * this.CONFIG.GAP_DENSITY_FACTOR && 
             rightDensity > gapThreshold * this.CONFIG.GAP_DENSITY_FACTOR) {
             return bestGapCenter;
         }
    }
    
    return null;
  }

  /**
   * 计算区域平均密度
   */
  private getAverageDensity(histogram: number[], start: number, end: number): number {
      const s = Math.floor(Math.max(0, start));
      const e = Math.floor(Math.min(histogram.length - 1, end));
      if (e <= s) return 0;
      
      let sum = 0;
      for (let i = s; i <= e; i++) sum += histogram[i];
      return sum / (e - s + 1);
  }

  /**
   * 将散乱的items按Y坐标聚类成行
   */
  private clusterItemsIntoLines(items: TextItem[]): TextItem[][] {
    if (items.length === 0) return [];
    
    // 按 Y 排序 (主要)，X (次要)
    const sorted = [...items].sort((a, b) => a.y - b.y || a.x - b.x);
    
    const lines: TextItem[][] = [];
    let currentLine: TextItem[] = [];

    for (const item of sorted) {
      if (currentLine.length === 0) {
        currentLine.push(item);
        continue;
      }

      const lastItem = currentLine[currentLine.length - 1];
      
      // 判断是否在同一行 (Y轴容差)
      if (Math.abs(item.y - lastItem.y) < this.CONFIG.Y_TOLERANCE) {
        currentLine.push(item);
      } else {
        // 新起一行
        lines.push(currentLine);
        currentLine = [item];
      }
    }
    
    if (currentLine.length > 0) lines.push(currentLine);

    // 行内按 X 排序
    return lines.map(line => line.sort((a, b) => a.x - b.x));
  }

  /**
   * 将行聚类成块 (段落)
   * 
   * 改进：更智能的段落分割算法
   */
  private clusterLinesIntoBlocks(lines: TextItem[][], stats: PageStatistics): TextBlock[] {
    const blocks: TextBlock[] = [];
    if (lines.length === 0) return blocks;

    let currentBlockLines: TextItem[][] = [];
    let previousLineBottom = 0;
    let previousLineHeight = stats.baseLineHeight;

    for (const line of lines) {
        const firstItem = line[0];
        const lineHeight = Math.max(...line.map(item => item.height));
        
        if (currentBlockLines.length === 0) {
            currentBlockLines.push(line);
            previousLineBottom = firstItem.y + lineHeight;
            previousLineHeight = lineHeight;
            continue;
        }

        const currentLineTop = firstItem.y;
        const gap = currentLineTop - previousLineBottom;
        
        // 动态段落间距阈值
        const avgLineHeight = (previousLineHeight + lineHeight) / 2;
        const paragraphThreshold = avgLineHeight * this.CONFIG.PARAGRAPH_GAP_RATIO;
        
        if (gap > paragraphThreshold) {
            // 结束当前块
            blocks.push(this.createBlockFromLines(currentBlockLines, stats));
            currentBlockLines = [line];
        } else {
            currentBlockLines.push(line);
        }
        
        previousLineBottom = firstItem.y + lineHeight;
        previousLineHeight = lineHeight;
    }
    
    if (currentBlockLines.length > 0) {
        blocks.push(this.createBlockFromLines(currentBlockLines, stats));
    }

    return blocks;
  }

  /**
   * 从行创建文本块
   */
  private createBlockFromLines(lines: TextItem[][], stats: PageStatistics): TextBlock {
    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    let fullText = '';
    
    let totalFontSize = 0;
    let totalItems = 0;

    for (const line of lines) {
       for (const item of line) {
         if (item.x < minX) minX = item.x;
         if (item.y < minY) minY = item.y;
         if (item.x + item.width > maxX) maxX = item.x + item.width;
         if (item.y + item.height > maxY) maxY = item.y + item.height;
         
         if (item.fontSize) {
             totalFontSize += item.fontSize;
             totalItems++;
         }
       }
       
       // 拼接行文本
       const lineText = line.map(i => i.str).join(' '); 
       fullText += lineText + '\n';
    }
    
    const avgFontSize = totalItems > 0 ? totalFontSize / totalItems : stats.baseFontSize;

    return {
      x: minX,
      y: minY,
      width: maxX - minX,
      height: maxY - minY,
      lines: lines,
      text: fullText.trim(),
      type: 'paragraph', // 默认类型，后续会重新分类
      columnIndex: 0,
      metadata: {
        avgFontSize: avgFontSize,
        lineCount: lines.length
      }
    };
  }

  /**
   * 对块进行语义分类
   * 
   * 识别：
   * - 一级标题 (大字号，少行数)
   * - 二级标题 (中字号，少行数)
   * - 列表 (包含列表标记)
   * - 引用 (特定格式或缩进)
   * - 段落 (正常字号)
   */
  private classifyBlocks(blocks: TextBlock[], stats: PageStatistics): void {
    for (const block of blocks) {
      const metadata = block.metadata || {};
      const avgFontSize = metadata.avgFontSize || stats.baseFontSize;
      const lineCount = metadata.lineCount || 1;
      const text = block.text;
      
      // 优先级1: 列表识别
      if (this.isListBlock(text)) {
        block.type = 'list';
        block.metadata = metadata;
        continue;
      }
      
      // 优先级2: 标题识别
      if (lineCount <= this.CONFIG.HEADER_MAX_LINES) {
        // 大标题（1.4倍以上字号）
        if (avgFontSize > stats.baseFontSize * this.CONFIG.LARGE_HEADER_FONT_RATIO) {
          block.type = 'header';
          metadata.headerLevel = 1;
        }
        // 普通标题（1.15倍以上字号）
        else if (avgFontSize > stats.baseFontSize * this.CONFIG.HEADER_FONT_RATIO) {
          block.type = 'header';
          metadata.headerLevel = 2;
        }
      }
      
      // 优先级3: 引用识别
      if (this.isQuoteBlock(block, stats)) {
        block.type = 'quote';
      }
      
      // 更新metadata
      block.metadata = metadata;
    }
  }

  /**
   * 检测是否为列表块
   */
  private isListBlock(text: string): boolean {
    const lines = text.split('\n').filter(l => l.trim());
    if (lines.length === 0) return false;
    
    let listItemCount = 0;
    
    for (const line of lines) {
      const trimmed = line.trim();
      // 检测常见的列表标记
      if (/^[\d]+\./.test(trimmed) ||           // 1. 2. 3.
          /^[•\-\*\+]/.test(trimmed) ||         // • - * +
          /^\([a-z]\)/.test(trimmed) ||         // (a) (b) (c)
          /^[ivxIVX]+\./.test(trimmed)) {       // i. ii. iii.
        listItemCount++;
      }
    }
    
    // 如果超过50%的行都有列表标记，判定为列表
    return listItemCount >= lines.length * 0.5;
  }

  /**
   * 检测是否为引用块
   * 引用通常有特殊的缩进或字号
   */
  private isQuoteBlock(block: TextBlock, stats: PageStatistics): boolean {
    const metadata = block.metadata || {};
    const avgFontSize = metadata.avgFontSize || stats.baseFontSize;
    
    // 引用通常字号略小
    if (avgFontSize < stats.baseFontSize * 0.95) {
      // 检查是否有缩进（相对于页边距）
      // 这需要更多上下文信息，暂时简化处理
      return false;
    }
    
    return false;
  }
}
