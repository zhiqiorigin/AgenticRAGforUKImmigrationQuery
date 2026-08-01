/**
 * 通用类型定义
 */

export interface ApiResponse<T = any> {
  code: string;
  message: string;
  data?: T;
  timestamp: number;
  requestId: string;
}

export interface PaginationQuery {
  page: number;
  limit: number;
  skip?: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  limit: number;
  hasMore: boolean;
}

export interface ErrorResponse {
  code: string;
  message: string;
  details?: Record<string, any>;
  timestamp: number;
  path: string;
}
