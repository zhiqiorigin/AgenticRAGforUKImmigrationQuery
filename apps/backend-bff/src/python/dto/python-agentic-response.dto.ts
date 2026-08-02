export interface PythonCitation {
  source_id?: string;
  title?: string;
  url?: string;
  category?: string | null;
  topic_name?: string | null;
  topic_slug?: string | null;
  category_path?: string[];
  section_path?: string[];
  section_title?: string | null;
  snippet?: string;
  score?: number;
}

export interface PythonAgentState {
  [key: string]: unknown;
}

export interface PythonAgenticResponse {
  question?: string;
  answer?: string;
  citations?: PythonCitation[];
  retrieval_count?: number;
  agent_state?: PythonAgentState;
  conversation_id?: string | null;
  application_proposal_draft?: Record<string, unknown> | null;
  selected_application_case_ref?: string | null;
  application_task_mode?: string | null;
  application_case_selection?: Record<string, unknown> | null;
  private_observability?: Record<string, unknown> | null;
}
