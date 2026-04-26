# PDF 解析器重构说明

## 改进概览

本次重构对 PDF 解析器进行了全面升级，主要解决了以下问题：

1. **增强的双栏检测** - 支持复杂论文的混合布局
2. **集成 Processor 架构** - 使用核心处理器进行元素分类
3. **更准确的元素识别** - 支持多种元素类型
4. **优化的坐标处理** - 更准确的字体和位置信息提取

---

## 主要改进

### 1. Layout Analyzer 重构 (`layout.analyzer.ts`)

#### 核心架构改进

- **配置化参数**: 所有阈值和参数集中在 `CONFIG` 对象中，便于调整
- **模块化流程**: 将分析过程分为5个清晰的阶段
  1. 预处理（过滤噪声）
  2. 统计分析（计算基准字号）
  3. 自适应分栏检测
  4. 分区域处理
  5. 语义分析

#### 增强的双栏检测

**问题**: 原算法无法处理复杂论文布局（标题/摘要单栏 + 正文双栏）

**解决方案**:
- 使用窄元素过滤策略，排除通栏内容的干扰
- 高分辨率 X 轴投影直方图
- 自适应阈值检测（而非固定阈值）
- 间隙有效性验证（检查两侧密度）

```typescript
// 核心改进
const narrowItems = items.filter(
  item => item.width <= pageWidth * 0.65  // 过滤宽元素
);
```

#### 智能段落分割

- 动态段落间距阈值（基于行高）
- 考虑字体大小变化
- 更准确的块边界检测

#### 元素分类增强

新增支持的元素类型：
- ✅ 多级标题 (1级、2级)
- ✅ 列表 (有序、无序)
- ✅ 引用/摘要
- ✅ 表格单元格
- ✅ 段落

**标题识别规则**:
```typescript
// 一级标题: 字号 > 基准字号 * 1.4
if (avgFontSize > baseFontSize * 1.4 && lineCount <= 4) {
  type = 'header';
  headerLevel = 1;
}

// 二级标题: 字号 > 基准字号 * 1.15
if (avgFontSize > baseFontSize * 1.15 && lineCount <= 4) {
  type = 'header';
  headerLevel = 2;
}
```

**列表识别**:
- 检测多种列表标记: `1.`, `•`, `-`, `*`, `(a)`, `i.`
- 基于行内标记比例判断（>50%）

---

### 2. Processor 架构集成

#### 新增 Processors

创建了完整的元素处理器体系：

1. **HeaderProcessor** - 标题处理
   - 支持多级标题（根据 metadata.headerLevel）
   - 自动生成对应级别的 Markdown 标题

2. **ListProcessor** - 列表处理
   - 识别有序/无序列表
   - 保留原有列表标记
   - 自动添加默认标记

3. **QuoteProcessor** - 引用处理
   - 转换为 Markdown 引用格式
   - 每行添加 `>` 前缀

4. **TableProcessor** - 表格处理
   - 基础表格单元格支持
   - 为完整表格识别预留接口

5. **TextProcessor** - 文本处理
   - 保持原有段落格式

#### Factory 模式

更新 `ElementProcessorFactory` 以支持所有新处理器：

```typescript
static create(block: TextBlock): BaseElementProcessor {
  switch (block.type) {
    case 'header': return new HeaderProcessor();
    case 'list': return new ListProcessor();
    case 'quote': return new QuoteProcessor();
    case 'table_cell': return new TableProcessor();
    default: return new TextProcessor();
  }
}
```

---

### 3. PDF Parser 优化 (`pdf.parser.ts`)

#### 更准确的坐标转换

```typescript
// 改进前: 简单的 Y 轴翻转
y: viewport.height - ty - (item.height || 0)

// 改进后: 考虑实际高度
const height = item.height || fontSize;
const y = viewport.height - ty - height;
y: Math.max(0, y)  // 防止负值
```

#### 更好的字体大小提取

```typescript
// 从 transform 矩阵中提取
const scaleX = Math.abs(item.transform[0]);
const scaleY = Math.abs(item.transform[3]);
const fontSize = Math.max(scaleX, scaleY);
```

#### 增强的数据保留

- 在 `PageContent` 中添加 `rawItems` 字段
- 便于调试和二次处理

---

### 4. 类型系统增强 (`types.ts`)

扩展 `TextBlock` 接口：

```typescript
export interface TextBlock extends BoundingBox {
  // ... 原有字段
  type: 'paragraph' | 'header' | 'footer' | 'table_cell' | 'list' | 'quote' | 'unknown';
  metadata?: {
    avgFontSize?: number;
    lineCount?: number;
    headerLevel?: number;
    [key: string]: any;  // 扩展字段
  };
}
```

---

## 使用示例

### 基本使用

```typescript
import { DocumentProcessor } from './core/document.processor';
import { readFileSync } from 'fs';

const processor = new DocumentProcessor();
const pdfBuffer = readFileSync('paper.pdf');

// 解析并转换为 Markdown
const markdown = await processor.process(pdfBuffer, {
  analyzeLayout: true  // 启用版面分析（默认）
});

console.log(markdown);
```

### 自定义配置

如需调整检测参数，可以修改 `LayoutAnalyzer` 中的 `CONFIG` 对象：

```typescript
private readonly CONFIG = {
  WIDE_ELEMENT_THRESHOLD: 0.7,  // 调整通栏阈值
  HEADER_FONT_RATIO: 1.2,        // 调整标题字号比例
  MIN_GAP_WIDTH: 10,             // 调整最小间隙宽度
  // ...
};
```

---

## 测试建议

建议使用以下类型的 PDF 进行测试：

1. **简单双栏论文** - 验证基本双栏检测
2. **混合布局论文** - 验证标题单栏 + 正文双栏
3. **包含列表的文档** - 验证列表识别
4. **多级标题文档** - 验证标题层级识别
5. **单栏文档** - 验证单栏处理

---

## 下一步改进方向

1. **表格完整识别** - 检测多单元格表格结构
2. **图片提取** - 支持图片和图表提取
3. **公式识别** - 支持数学公式检测
4. **引用检测** - 识别参考文献区域
5. **三栏布局** - 支持三栏及更多栏布局
6. **语言检测** - 针对不同语言优化处理
7. **样式保留** - 保留粗体、斜体等样式信息

---

## 技术要点

### 双栏检测算法

1. **X轴投影**: 统计每个X坐标位置的文本密度
2. **间隙查找**: 在中心区域（25%-75%）寻找最宽的低密度区域
3. **有效性验证**: 检查间隙两侧是否有足够的内容密度

### 元素分类优先级

1. 列表 > 标题 > 引用 > 段落
2. 优先识别明确特征（如列表标记）
3. 再根据统计特征（字号、行数）分类

### 坐标系转换

- PDF.js 使用左下角原点
- 需要转换为左上角原点（Web标准）
- 公式: `y_screen = viewport.height - y_pdf - height`

---

## 文件结构

```
packages/doc-parser/src/
├── common/
│   └── types.ts                    # 类型定义（已扩展）
├── core/
│   ├── document.processor.ts       # 文档处理主入口
│   ├── element-processor.factory.ts # 处理器工厂（已更新）
│   └── processors/
│       ├── base.processor.ts       # 基础接口
│       ├── header.processor.ts     # 标题处理（已增强）
│       ├── text.processor.ts       # 文本处理
│       ├── list.processor.ts       # 列表处理（新增）
│       ├── quote.processor.ts      # 引用处理（新增）
│       └── table.processor.ts      # 表格处理（新增）
└── pdf/
    ├── layout.analyzer.ts          # 版面分析（完全重构）
    └── pdf.parser.ts               # PDF解析（已优化）
```

---

## 总结

本次重构显著提升了 PDF 解析器的能力：

✅ 支持复杂论文布局的双栏检测  
✅ 完整的元素分类体系  
✅ 模块化和可扩展的架构  
✅ 更准确的坐标和字体处理  
✅ 便于调试和优化的设计  

现在解析器可以处理大多数学术论文和技术文档的复杂布局！
