/**
 * AI 相关类型定义
 */

export interface AIRequest {
  id: string;
  userId?: string;
  timestamp: number;
  metadata?: Record<string, any>;
}

export interface AIResponse {
  id: string;
  status: 'success' | 'error' | 'processing';
  data?: any;
  error?: {
    code: string;
    message: string;
  };
  metadata?: Record<string, any>;
}

export interface RAGContext {
  query: string;
  documents: Array<{
    id: string;
    content: string;
    metadata?: Record<string, any>;
  }>;
}

export interface AgentContext {
  goal: string;
  tools: string[];
  memory?: Record<string, any>;
}

export enum AIMode {
  RAG = 'rag',
  AGENT = 'agent',
  MULTIAGENT = 'multiagent',
  MCP = 'mcp',
}
