export interface PythonAgenticRequest {
  question: string;
  knowledge_base_id?: string;
  conversation_id?: string;
  user_id?: string;
  case_id?: string;
  run_id?: string;
  after_sequence?: number;
  application_context?: Record<string, unknown>;
  image_attachments?: Array<{
    id: string;
    name: string;
    media_type: 'image/jpeg' | 'image/png' | 'image/webp';
    data_url: string;
    size: number;
    width?: number;
    height?: number;
  }>;
}
