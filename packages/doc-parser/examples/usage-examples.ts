/**
 * PDF 解析器使用示例
 * 
 * 演示如何使用重构后的 PDF 解析器
 */

import { DocumentProcessor } from '../src/core/document.processor';
import { PdfParser } from '../src/pdf/pdf.parser';
import * as fs from 'fs';
import * as path from 'path';

const { readFileSync, writeFileSync } = fs;

/**
 * 示例1: 基本使用 - 完整流程（PDF -> Markdown）
 */
async function example1_basicUsage() {
  console.log('=== 示例1: 基本使用 ===\n');
  
  // 创建文档处理器
  const processor = new DocumentProcessor('./output', './images');
  
  // 读取 PDF 文件
  const pdfPath = './sample.pdf';  // 替换为实际PDF路径
  const pdfBuffer = readFileSync(pdfPath);
  
  // 解析并转换为 Markdown
  const markdown = await processor.process(pdfBuffer, {
    analyzeLayout: true,  // 启用版面分析（默认开启）
    includeImages: false  // 暂不提取图片
  });
  
  // 输出或保存结果
  console.log('Markdown 输出:');
  console.log(markdown);
  
  // 保存到文件
  writeFileSync('./output.md', markdown, 'utf-8');
  console.log('\n✓ Markdown 已保存到 output.md\n');
}

/**
 * 示例2: 仅解析布局 - 不转换为 Markdown
 */
async function example2_layoutOnly() {
  console.log('=== 示例2: 仅解析布局 ===\n');
  
  // 直接使用 PdfParser
  const parser = new PdfParser();
  
  const pdfBuffer = readFileSync('./sample.pdf');
  
  // 解析 PDF，获取结构化数据
  const pages = await parser.parse(pdfBuffer, {
    analyzeLayout: true
  });
  
  // 查看解析结果
  console.log(`总页数: ${pages.length}\n`);
  
  for (const page of pages) {
    console.log(`\n页面 ${page.pageNumber}:`);
    console.log(`  尺寸: ${page.width.toFixed(1)} x ${page.height.toFixed(1)}`);
    console.log(`  块数量: ${page.blocks.length}`);
    
    // 显示每个块的信息
    for (const block of page.blocks) {
      const preview = block.text.substring(0, 50).replace(/\n/g, ' ');
      console.log(`  - [${block.type}] ${preview}...`);
      
      if (block.type === 'header') {
        console.log(`    标题级别: ${block.metadata?.headerLevel || 'N/A'}`);
      }
    }
  }
}

/**
 * 示例3: 分析文档统计信息
 */
async function example3_statistics() {
  console.log('=== 示例3: 文档统计 ===\n');
  
  const parser = new PdfParser();
  const pdfBuffer = readFileSync('./sample.pdf');
  const pages = await parser.parse(pdfBuffer);
  
  // 统计各类型元素数量
  const stats = {
    headers: 0,
    paragraphs: 0,
    lists: 0,
    quotes: 0,
    tables: 0,
    total: 0
  };
  
  for (const page of pages) {
    for (const block of page.blocks) {
      stats.total++;
      switch (block.type) {
        case 'header': stats.headers++; break;
        case 'paragraph': stats.paragraphs++; break;
        case 'list': stats.lists++; break;
        case 'quote': stats.quotes++; break;
        case 'table_cell': stats.tables++; break;
      }
    }
  }
  
  console.log('文档元素统计:');
  console.log(`  总块数: ${stats.total}`);
  console.log(`  标题: ${stats.headers}`);
  console.log(`  段落: ${stats.paragraphs}`);
  console.log(`  列表: ${stats.lists}`);
  console.log(`  引用: ${stats.quotes}`);
  console.log(`  表格: ${stats.tables}\n`);
}

/**
 * 示例4: 提取特定类型的内容
 */
async function example4_extractHeaders() {
  console.log('=== 示例4: 提取所有标题 ===\n');
  
  const parser = new PdfParser();
  const pdfBuffer = readFileSync('./sample.pdf');
  const pages = await parser.parse(pdfBuffer);
  
  console.log('文档大纲:\n');
  
  for (const page of pages) {
    for (const block of page.blocks) {
      if (block.type === 'header') {
        const level = block.metadata?.headerLevel || 2;
        const indent = '  '.repeat(level - 1);
        console.log(`${indent}${level === 1 ? '●' : '○'} ${block.text}`);
      }
    }
  }
  console.log();
}

/**
 * 示例5: 自定义处理流程
 */
async function example5_customProcessing() {
  console.log('=== 示例5: 自定义处理 ===\n');
  
  const parser = new PdfParser();
  const pdfBuffer = readFileSync('./sample.pdf');
  const pages = await parser.parse(pdfBuffer);
  
  // 自定义: 只输出第一页的内容
  const firstPage = pages[0];
  
  console.log(`处理第一页 (共 ${firstPage.blocks.length} 个块):\n`);
  
  for (const block of firstPage.blocks) {
    // 自定义格式化
    if (block.type === 'header') {
      const level = block.metadata?.headerLevel || 2;
      console.log(`\n${'#'.repeat(level)} ${block.text}\n`);
    } else if (block.type === 'list') {
      const lines = block.text.split('\n');
      lines.forEach(line => {
        if (line.trim()) {
          console.log(`  • ${line.trim()}`);
        }
      });
      console.log();
    } else {
      console.log(block.text);
      console.log();
    }
  }
}

/**
 * 示例6: 检测文档布局类型
 */
async function example6_detectLayout() {
  console.log('=== 示例6: 检测布局类型 ===\n');
  
  const parser = new PdfParser();
  const pdfBuffer = readFileSync('./sample.pdf');
  const pages = await parser.parse(pdfBuffer);
  
  for (const page of pages) {
    // 检查是否有双栏布局
    const hasMultipleColumns = page.blocks.some(b => b.columnIndex === 1);
    
    // 检查是否有混合布局（既有单栏又有双栏）
    const hasSingleColumn = page.blocks.some(b => b.columnIndex === 0);
    const hasTwoColumns = page.blocks.some(b => b.columnIndex === 1);
    const isMixedLayout = hasSingleColumn && hasTwoColumns;
    
    console.log(`页面 ${page.pageNumber}:`);
    console.log(`  布局类型: ${isMixedLayout ? '混合布局' : hasMultipleColumns ? '双栏' : '单栏'}`);
    
    if (hasMultipleColumns) {
      const leftBlocks = page.blocks.filter(b => b.columnIndex === 0).length;
      const rightBlocks = page.blocks.filter(b => b.columnIndex === 1).length;
      console.log(`  左栏块数: ${leftBlocks}`);
      console.log(`  右栏块数: ${rightBlocks}`);
    }
    console.log();
  }
}

/**
 * 主函数 - 运行所有示例
 */
async function main() {
  console.log('\n' + '='.repeat(60));
  console.log('PDF 解析器使用示例');
  console.log('='.repeat(60) + '\n');
  
  try {
    // 运行示例（根据需要取消注释）
    
    // await example1_basicUsage();
    // await example2_layoutOnly();
    // await example3_statistics();
    // await example4_extractHeaders();
    // await example5_customProcessing();
    // await example6_detectLayout();
    
    console.log('提示: 取消注释 main() 函数中的示例来运行');
    console.log('确保将 ./sample.pdf 替换为实际的 PDF 文件路径\n');
    
  } catch (error) {
    console.error('错误:', error);
  }
}

// 如果直接运行此文件
// Note: 使用 tsx 或 ts-node 运行: npx tsx examples/usage-examples.ts
// main().catch(console.error);

export {
  example1_basicUsage,
  example2_layoutOnly,
  example3_statistics,
  example4_extractHeaders,
  example5_customProcessing,
  example6_detectLayout
};
