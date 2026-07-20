export interface PythonAgenticRequest {
  question: string;
  top_k?: number;
  knowledge_base_id?: string;
  conversation_id?: string;
  user_id?: string;
  category?: string;
  known_facts?: Record<string, unknown>;
  prior_intent?: string;
}
