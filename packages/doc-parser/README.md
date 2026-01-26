# @memora/doc-parser

Advanced document parser tailored for RAG (Retrieval-Augmented Generation) pipelines, featuring intelligent layout analysis for academic papers and complex PDF documents.

## Features

- **Pure Node.js**: Built on top of `pdfjs-dist`, no external Python/binary dependencies required.
- **Layout Analysis**:
  - **Column Detection**: Automatically identifies multi-column layouts (e.g., academic papers) and reorders text blocks for correct reading order.
  - **Line Clustering**: Groups scattered text fragments into semantic lines.
  - **Block Aggregation**: Reconstructs paragraphs from lines based on vertical spacing.
- **TypeScript First**: Full type definitions included.

## Installation

```bash
pnpm add @memora/doc-parser
```

## Usage

```typescript
import { PdfParser } from '@memora/doc-parser';
import * as fs from 'fs';

async function main() {
  const buffer = fs.readFileSync('paper.pdf');
  const parser = new PdfParser();
  
  // Parse with layout analysis enabled (default)
  const pages = await parser.parse(buffer, { analyzeLayout: true });

  for (const page of pages) {
    console.log(`Page ${page.pageNumber}:`);
    for (const block of page.blocks) {
      console.log(`[${block.type}] ${block.text}`);
    }
  }
}
```

## Architecture

This package is designed to be the "Eyes" of the Memora system. It converts raw PDF binary streams into structured, semantically meaningful text blocks (`TextBlock`), which are then consumed by the vectorization pipeline.

- `PdfParser`: Wrapper around `pdfjs-dist` to extract raw text items with coordinates.
- `LayoutAnalyzer`: The core algorithm that processes coordinate data to reconstruct the visual layout.
