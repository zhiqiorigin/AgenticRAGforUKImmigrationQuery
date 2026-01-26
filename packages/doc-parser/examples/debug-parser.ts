import { DocumentProcessor } from '../src/core/document.processor';
import * as fs from 'fs';
import * as path from 'path';

async function main() {
  const filePath = process.argv[2];
  if (!filePath) {
    console.error('Please provide a PDF file path.');
    console.error('Usage: ts-node examples/debug-parser.ts <path-to-pdf>');
    process.exit(1);
  }

  const absolutePath = path.resolve(filePath);
  if (!fs.existsSync(absolutePath)) {
    console.error(`File not found: ${absolutePath}`);
    process.exit(1);
  }

  console.log(`Parsing file: ${absolutePath}`);
  const buffer = fs.readFileSync(absolutePath);

  // 使用新的 DocumentProcessor 架构
  // 它封装了 解析 -> 排序 -> 元素处理 的全流程
  const outputDir = path.dirname(absolutePath); // 输出到同级目录
  const imagesDir = path.join(outputDir, 'images'); // 图片目录 (虽然目前还是空的)
  
  if (!fs.existsSync(imagesDir)) {
      // fs.mkdirSync(imagesDir, { recursive: true });
  }

  const processor = new DocumentProcessor(outputDir, imagesDir);
  
  try {
    const markdownContent = await processor.process(buffer);
    
    // 输出 Markdown 文件
    const outputPath = absolutePath + '.debug.md';
    fs.writeFileSync(outputPath, markdownContent);
    console.log(`\n✅ Markdown generated successfully: ${outputPath}`);
    
    // 同时也打印部分预览到控制台
    console.log('\n--- Markdown Preview (First 500 chars) ---');
    console.log(markdownContent.substring(0, 500));
    console.log('...\n------------------------------------------');
    
  } catch (error) {
    console.error('Error processing document:', error);
  }
}

main().catch(err => {
  console.error(err);
});
