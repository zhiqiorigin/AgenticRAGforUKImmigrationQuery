export interface PythonAgenticRequest {
  question: string;
  knowledge_base_id?: string;
  conversation_id?: string;
  user_id?: string;
  case_id?: string;
  run_id?: string;
}
