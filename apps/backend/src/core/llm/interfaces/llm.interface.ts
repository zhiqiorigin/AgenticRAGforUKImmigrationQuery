/**
 * LLM 基础服务接口
 *
 * ⚠️ 红线原则：LLM 基础层不应承担任何业务语义
 * 禁止的功能：
 * - 文档检索
 * - 上下文拼接
 * - 对话历史管理
 * - Agent 决策
 *
 * 这些能力应由上层模块组合 LLM 完成，而非侵入 LLM 本身。
 */
export interface LLMService {
  /**
   * 基础对话 - 只负责与 LLM API 的直接交互
   * @param messages 消息列表（不包含业务逻辑）
   * @param options 基础选项（温度、最大token等）
   */
  chat(messages: ChatMessage[], options?: ChatOptions): Promise<ChatResponse>;

  /**
   * 获取服务信息
   */
  getInfo(): LLMInfo;
}

/**
 * 聊天消息
 */
export interface ChatMessage {
  role: 'system' | 'user' | 'assistant';
  content: string;
}

/**
 * 聊天选项
 */
export interface ChatOptions {
  temperature?: number;
  maxTokens?: number;
  stream?: boolean;
  [key: string]: any;
}

/**
 * 聊天响应
 */
export interface ChatResponse {
  content: string;
  usage?: TokenUsage;
  finishReason?: string;
  metadata?: Record<string, any>;
}

/**
 * Token 使用统计
 */
export interface TokenUsage {
  promptTokens: number;
  completionTokens: number;
  totalTokens: number;
}

/**
 * LLM 服务信息
 */
export interface LLMInfo {
  provider: string;
  model: string;
  type: 'api' | 'local';
  capabilities: string[];
}

/**
 * LLM 配置
 */
export interface LLMConfig {
  provider: 'openai' | 'ollama' | 'deepseek';
  model: string;
  apiKey?: string;
  baseUrl?: string;
  temperature?: number;
  maxTokens?: number;
}