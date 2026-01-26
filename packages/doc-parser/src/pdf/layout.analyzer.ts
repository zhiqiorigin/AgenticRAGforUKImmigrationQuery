import { TextItem, TextBlock, PageContent, BoundingBox } from '../common/types';

/**
 * 负责基于几何坐标的版面分析
 * 核心功能：
 * 1. 行聚合 (Line Clustering)
 * 2. 栏检测 (Column Detection)
 * 3. 阅读顺序重排 (Reading Order Sorting)
 */
export class LayoutAnalyzer {
  
  /**
   * 主要入口：将一页零散的 TextItems 组装成有语义顺序的 TextBlocks
   */
  public analyzePage(items: TextItem[], pageWidth: number, pageHeight: number): TextBlock[] {
    if (!items || items.length === 0) return [];

    // 1. 初步清洗：过滤掉极小的噪声 (Artifacts) 和 页眉页脚
    const validItems = this.filterArtifacts(items, pageHeight);

    // 计算页面基准字号 (Mode)
    const fontFreq: Record<number, number> = {};
    for (const item of validItems) {
        const fs = Math.round(item.fontSize || 0);
        if (fs > 0) fontFreq[fs] = (fontFreq[fs] || 0) + 1;
    }
    let baseFontSize = 10; // default
    let maxFreq = 0;
    for (const fsStr in fontFreq) {
        if (fontFreq[fsStr] > maxFreq) {
            maxFreq = fontFreq[fsStr];
            baseFontSize = Number(fsStr);
        }
    }

    // 2. 检测页面栏数 (单栏 vs 双栏) & 获取分割点
    // 关键优化：为了解决混合排版（Mixed Layout, 如 Header/Abstract 单栏 + 正文双栏）的问题，
    // 我们在检测分栏时，先过滤掉那些明显是通栏的宽元素（例如宽度超过 65% 的行）。
    // 这样剩下的行就是短行，更容易暴露中间的 Gap。
    const detectionItems = validItems.filter(i => i.width <= pageWidth * 0.65);
    
    // 如果过滤后剩下的 items 太少（说明几乎全是通栏），则大概率是单栏
    let splitX: number | null = null;
    if (detectionItems.length > validItems.length * 0.1) {
       splitX = this.findColumnSplit(detectionItems, pageWidth);
    }
    
    const isTwoColumn = splitX !== null;
    
    let blocks: TextBlock[] = [];

    if (isTwoColumn && splitX !== null) {
        // 双栏模式：需要先拆分 Item，再分别聚类，防止跨栏合并行
        const leftItems: TextItem[] = [];
        const rightItems: TextItem[] = [];
        
        const BUFFER = 5;

        for (const item of validItems) {
            const itemLeft = item.x;
            const itemRight = item.x + item.width;
            
            // 是否真正“横跨”了分割线
            const spansAcross = (itemLeft < splitX - BUFFER) && (itemRight > splitX + BUFFER);
            
            if (spansAcross) {
                // 如果宽度极大 (>85%)，肯定是通栏。否则按中心点分。
                if (item.width > pageWidth * 0.85) {
                    leftItems.push(item);
                } else {
                     // 按中心点分配
                     if ((itemLeft + item.width/2) < splitX) {
                         leftItems.push(item);
                     } else {
                         rightItems.push(item);
                     }
                }
            } else {
                // 没有横跨
                if ((itemLeft + item.width/2) < splitX) {
                    leftItems.push(item);
                } else {
                    rightItems.push(item);
                }
            }
        }

        // 分别聚类
        const leftBlocks = this.processUtils(leftItems, pageWidth, 0, baseFontSize);
        const rightBlocks = this.processUtils(rightItems, pageWidth, 1, baseFontSize);
        
        blocks = [...leftBlocks, ...rightBlocks];
        
        // 双栏排序：先按 Column Index，再按 Y
        blocks.sort((a, b) => {
            if (a.columnIndex !== b.columnIndex) {
                return (a.columnIndex || 0) - (b.columnIndex || 0);
            }
            return a.y - b.y;
        });

    } else {
        // 单栏模式：直接聚类
        blocks = this.processUtils(validItems, pageWidth, 0, baseFontSize);
        // 单栏排序：只按 Y
        blocks.sort((a, b) => a.y - b.y);
    }

    return blocks;
  }

  /**
   * 内部通用流程：聚类行 -> 聚类块
   */
  private processUtils(items: TextItem[], pageWidth: number, columnIndex: number, baseFontSize: number): TextBlock[] {
      const lines = this.clusterItemsIntoLines(items);
      const blocks = this.clusterLinesIntoBlocks(lines, pageWidth, baseFontSize);
      // 设置 Column Index
      blocks.forEach(b => b.columnIndex = columnIndex);
      return blocks;
  }


  /**
   * 过滤噪声和 Artifacts (页眉、页脚)
   */
  private filterArtifacts(items: TextItem[], pageHeight: number): TextItem[] {
    const HEADER_THRESHOLD = 0.08; // Top 8% 视为页眉区域
    const FOOTER_THRESHOLD = 0.92; // Bottom 8% 视为页脚区域

    return items.filter(item => {
      // 1. 过滤空字符串
      if (!item.str || item.str.trim().length === 0) return false;

      const fontSize = item.fontSize || 12;

      // 2. 坐标判定 (假设 Y=0 在顶部)
      // 如果 Y 坐标极小 (页眉)
      if (item.y < pageHeight * HEADER_THRESHOLD) {
         // 只有当它看起来不像大标题时才删 (通常标题 > 12px)
         if (fontSize < 11) {
             return false; 
         }
      }

      // 如果 Y 坐标极大 (页脚)
      if (item.y > pageHeight * FOOTER_THRESHOLD) {
         // 页脚通常只有页码，或者 copyright info，字体通常较小
         if (fontSize < 11) {
            return false;
         }
      }

      return true;
    });
  }

   /**
   * 自动寻找最佳的列分割线
   * 适用于：
   * 1. 传统的双栏布局 (中间有 Gap)
   * 2. 左侧行号/小标题，右侧正文 (非对称双栏)
   */
  private findColumnSplit(items: TextItem[], width: number): number | null {
    if (items.length === 0) return null;

    // 1. 构建高分辨率 X 轴投影 (Pixel-level projection)
    const binCount = Math.ceil(width);
    const histogram = new Array(binCount).fill(0);

    for (const item of items) {
        // 过滤掉可能是噪声的极小元素（例如单个标点，或者极其扁平的线条）
        // 只有当高度 > 2 且 宽度 > 2 时才参与投影
        if (item.height < 2 || item.width < 2) continue;

        const start = Math.floor(Math.max(0, item.x));
        const end = Math.floor(Math.min(binCount - 1, item.x + item.width));
        
        for (let i = start; i <= end; i++) {
            histogram[i]++;
        }
    }

    // 2. 寻找波谷 (Valley) - 改进版：寻找相对低谷，而非绝对低阈值
    // 假设分栏线一定在页面中间区域 [30%, 70%]
    const searchStart = Math.floor(width * 0.3);
    const searchEnd = Math.floor(width * 0.7);

    // 寻找搜索区域内的最小密度
    let minDensity = Infinity;
    for (let i = searchStart; i <= searchEnd; i++) {
        if (histogram[i] < minDensity) minDensity = histogram[i];
    }
    
    // 如果最小密度依然很大（说明满屏都是字），那可能就是单栏
    // 设定一个相对阈值：Gap 的密度不应该超过 Text 区域平均密度的 20%
    // 我们先估算一下“非 Gap”区域的平均密度 (粗略采样几个点)
    // 或者更简单：Gap 的密度必须很低（绝对值），或者相对于 items 总数很低
    
    // 这里的策略是：允许一定的基底噪声 (Base Noise)，比如 minDensity
    // 凡是 <= minDensity + tolerance 的都视为 Gap 候选
    // tolerance 可以是 totalItems * 0.005 (0.5%)
    const tolerance = Math.max(1, items.length * 0.005);
    const gapThreshold = minDensity + tolerance;
    
    // 寻找最宽的 Gap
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
    // Check trailing
    if (currentGapStart !== -1) {
        const gapW = (searchEnd + 1) - currentGapStart;
        if (gapW > bestGapWidth) {
            bestGapWidth = gapW;
            bestGapCenter = currentGapStart + gapW / 2;
        }
    }
    
    // 3. 验证 Gap 是否有效
    // 条件：
    // a. Gap 宽度不能太小 ( > 5px )
    // b. Gap 两侧必须有内容 (左侧 30px 内有高密度区，右侧 30px 内有高密度区)
    //    这能防止 Gap 其实是页边的留白，或者只是因为文字不均匀
    
    if (bestGapCenter !== -1 && bestGapWidth > 5) {
         // 检查两侧内容密度
         // 向左检查 50px，向右检查 50px
         const leftDensity = this.getAverageDensity(histogram, bestGapCenter - bestGapWidth/2 - 50, bestGapCenter - bestGapWidth/2);
         const rightDensity = this.getAverageDensity(histogram, bestGapCenter + bestGapWidth/2, bestGapCenter + bestGapWidth/2 + 50);
         
         // 简单的判断：两侧平均密度要显著高于 Gap 区域密度
         // 例如：至少是 gapThreshold 的 3 倍？或者如果 gapThreshold 是 0，则 > 0
         if (leftDensity > gapThreshold * 2 && rightDensity > gapThreshold * 2) {
             // console.log(`[Layout] Found Split at X=${bestGapCenter.toFixed(1)} (Width: ${bestGapWidth}, MinDensity: ${minDensity})`);
             return bestGapCenter;
         }
         
         // console.log(`[Layout] Split candidate rejected: X=${bestGapCenter}, W=${bestGapWidth}, L_Den=${leftDensity.toFixed(1)}, R_Den=${rightDensity.toFixed(1)}, GapThresh=${gapThreshold}`);
    } else {
         // console.log(`[Layout] No valid gap found in center region. BestWidth=${bestGapWidth}`);
    }
    
    return null;
  }

  // 辅助：计算区域平均密度
  private getAverageDensity(histogram: number[], start: number, end: number): number {
      const s = Math.floor(Math.max(0, start));
      const e = Math.floor(Math.min(histogram.length - 1, end));
      if (e <= s) return 0;
      
      let sum = 0;
      for (let i = s; i <= e; i++) sum += histogram[i];
      return sum / (e - s);
  }

  // 辅助：检查直方图某区间内是否有内容 (Deprecated, use getAverageDensity)
  private checkDensity(histogram: number[], start: number, end: number): boolean {
      return this.getAverageDensity(histogram, start, end) > 0;
  }



  /**
   * 将散乱的 items 按 Y 坐标聚类成行
   * 容差：3px
   */
  private clusterItemsIntoLines(items: TextItem[]): TextItem[][] {
    if (items.length === 0) return [];
    
    // 先按 Y 排序 (主要)，X (次要)
    const sorted = [...items].sort((a, b) => a.y - b.y || a.x - b.x);
    
    const lines: TextItem[][] = [];
    let currentLine: TextItem[] = [];
    
    const Y_TOLERANCE = 4; // pixels (稍微收紧一点，避免错行)

    for (const item of sorted) {
      if (currentLine.length === 0) {
        currentLine.push(item);
        continue;
      }

      const lastItem = currentLine[currentLine.length - 1];
      
      // 判断是否在同一行 (只看 Y，不看 X，因为我们已经拆分了栏)
      if (Math.abs(item.y - lastItem.y) < Y_TOLERANCE) {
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
   */
  private clusterLinesIntoBlocks(lines: TextItem[][], pageWidth: number, baseFontSize: number): TextBlock[] {
    const blocks: TextBlock[] = [];
    if (lines.length === 0) return blocks;

    let currentBlockLines: TextItem[][] = [];
    let previousLineBottom = 0;

    const baseLineHeight = lines[0][0]?.height || 12;
    // 段落间距阈值
    const PARAGRAPH_BREAK_RATIO = 1.6; 

    for (const line of lines) {
        const firstItem = line[0];
        
        if (currentBlockLines.length === 0) {
            currentBlockLines.push(line);
            previousLineBottom = firstItem.y + firstItem.height;
            continue;
        }

        const currentLineTop = firstItem.y;
        const gap = currentLineTop - previousLineBottom;
        
        if (gap > baseLineHeight * PARAGRAPH_BREAK_RATIO) {
            // 结束当前 block
            blocks.push(this.createBlockFromLines(currentBlockLines, baseFontSize));
            currentBlockLines = [line];
        } else {
             currentBlockLines.push(line);
        }
        previousLineBottom = firstItem.y + firstItem.height;
    }
    
    if (currentBlockLines.length > 0) {
        blocks.push(this.createBlockFromLines(currentBlockLines, baseFontSize));
    }

    return blocks;
  }

  private createBlockFromLines(lines: TextItem[][], baseFontSize: number): TextBlock {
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
       // 改进拼写逻辑：判断字间距? 
       // 目前简单处理: 每个 Item 视为一个独立的 "词" 或 "片段"，简单拼接
       const lineText = line.map(i => i.str).join(' '); 
       fullText += lineText + '\n';
    }
    
    const avgFontSize = totalItems > 0 ? totalFontSize / totalItems : baseFontSize;
    
    // 简单的标题检测规则:
    // 1. 平均字号显著大于基准字号 (例如 1.2 倍)
    // 2. 块的行数较少 (例如 <= 3 行)
    let type: TextBlock['type'] = 'paragraph';
    if (avgFontSize > baseFontSize * 1.15 && lines.length <= 4) {
        type = 'header';
    }

    return {
      x: minX,
      y: minY,
      width: maxX - minX,
      height: maxY - minY,
      lines: lines,
      text: fullText.trim(),
      type: type,
      columnIndex: 0 // Will be set by caller
    };
  }

  // sortBlocksForTwoColumns removed as it is now inline logic

}
