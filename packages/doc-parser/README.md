# @ukimmigrationcompass/doc-parser

Advanced document parser tailored for RAG (Retrieval-Augmented Generation) pipelines, featuring intelligent layout analysis for academic papers and complex PDF documents.

## ✨ Features

- **🚀 Pure Node.js**: Built on top of `pdfjs-dist`, no external Python/binary dependencies required.
- **🎯 Advanced Layout Analysis**:
  - **Adaptive Column Detection**: Automatically identifies multi-column layouts, including mixed layouts (single-column headers + double-column body)
  - **Smart Line Clustering**: Groups scattered text fragments into semantic lines with adaptive tolerance
  - **Intelligent Block Aggregation**: Reconstructs paragraphs with dynamic spacing analysis
  - **Reading Order Preservation**: Ensures correct text flow in complex layouts
- **📝 Rich Element Classification**:
  - Multi-level headers (H1, H2, etc.)
  - Lists (ordered and unordered)
  - Quotes and abstracts
  - Paragraphs
  - Tables (basic support)
- **🏗️ Extensible Architecture**: Processor-based system for easy customization
- **📘 TypeScript First**: Full type definitions included

## 🆕 Recent Improvements

**Version 2.0** brings major enhancements:

- ✅ **Complex Layout Support**: Handles mixed single/double column layouts common in academic papers
- ✅ **Enhanced Element Detection**: Accurate identification of headers, lists, and other elements
- ✅ **Processor Architecture**: Modular system for element-specific processing
- ✅ **Better Coordinate Handling**: Improved font size and position extraction
- ✅ **Configurable Parameters**: Easy adjustment of detection thresholds

See [REFACTOR_NOTES.md](./REFACTOR_NOTES.md) for detailed changes.

## 📦 Installation

```bash
pnpm add @ukimmigrationcompass/doc-parser
```

## 🚀 Quick Start

### Basic Usage

```typescript
import { DocumentProcessor } from '@ukimmigrationcompass/doc-parser';
import { readFileSync } from 'fs';

const processor = new DocumentProcessor();
const pdfBuffer = readFileSync('paper.pdf');

// Parse and convert to Markdown
const markdown = await processor.process(pdfBuffer);
console.log(markdown);
```

### Advanced Usage

```typescript
import { PdfParser } from '@ukimmigrationcompass/doc-parser';

const parser = new PdfParser();
const buffer = readFileSync('paper.pdf');

// Parse with layout analysis
const pages = await parser.parse(buffer, { analyzeLayout: true });

for (const page of pages) {
  console.log(`Page ${page.pageNumber}:`);
  
  for (const block of page.blocks) {
    console.log(`[${block.type}] ${block.text}`);
    
    // Access metadata
    if (block.type === 'header') {
      console.log(`  Level: ${block.metadata?.headerLevel}`);
    }
  }
}
```

## 📚 Examples

See [examples/usage-examples.ts](./examples/usage-examples.ts) for more examples:

- Basic PDF to Markdown conversion
- Layout-only parsing
- Document statistics
- Header extraction
- Custom processing
- Layout detection

## 🏗️ Architecture

This package is designed to be the document parsing layer of UKImmigrationCompass. It converts raw PDF binary streams into structured, semantically meaningful text blocks (`TextBlock`), which are then consumed by the vectorization pipeline.

### Core Components

- **`PdfParser`**: Wrapper around `pdfjs-dist` to extract raw text items with coordinates
- **`LayoutAnalyzer`**: Advanced algorithm for layout reconstruction
  - Page statistics analysis
  - Adaptive column detection
  - Line and block clustering
  - Element classification
- **`DocumentProcessor`**: High-level API for PDF to Markdown conversion
- **`ElementProcessorFactory`**: Factory for element-specific processors
- **Processors**: Specialized handlers for different element types
  - `HeaderProcessor`: Multi-level headers
  - `ListProcessor`: Ordered/unordered lists
  - `QuoteProcessor`: Block quotes
  - `TableProcessor`: Table cells
  - `TextProcessor`: Regular paragraphs

### Processing Pipeline

```
PDF Buffer
    ↓
PdfParser (coordinate extraction)
    ↓
LayoutAnalyzer (layout reconstruction)
    ↓
Element Classification
    ↓
Processors (element-specific formatting)
    ↓
Markdown Output
```

## 🎛️ Configuration

Adjust detection parameters in `LayoutAnalyzer`:

```typescript
private readonly CONFIG = {
  WIDE_ELEMENT_THRESHOLD: 0.65,  // Width threshold for column detection
  HEADER_FONT_RATIO: 1.15,        // Font size ratio for headers
  MIN_GAP_WIDTH: 8,               // Minimum column gap width
  PARAGRAPH_GAP_RATIO: 1.5,       // Paragraph spacing ratio
  // ... more options
};
```

## 📖 API Reference

### PdfParser

```typescript
class PdfParser {
  async parse(buffer: Buffer, options?: ParseOptions): Promise<PageContent[]>
}

interface ParseOptions {
  analyzeLayout?: boolean;   // Enable layout analysis (default: true)
  includeImages?: boolean;   // Extract images (not yet implemented)
}
```

### DocumentProcessor

```typescript
class DocumentProcessor {
  constructor(outputDir?: string, imagesDir?: string)
  async process(buffer: Buffer, options?: ParseOptions): Promise<string>
}
```

### TextBlock

```typescript
interface TextBlock {
  x: number;
  y: number;
  width: number;
  height: number;
  lines: TextItem[][];
  text: string;
  type: 'paragraph' | 'header' | 'footer' | 'table_cell' | 'list' | 'quote' | 'unknown';
  columnIndex?: number;
  metadata?: {
    avgFontSize?: number;
    lineCount?: number;
    headerLevel?: number;
  };
}
```
