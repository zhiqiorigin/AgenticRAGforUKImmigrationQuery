import { PythonAgenticResponse } from './python-agentic-response.dto';

export type PythonAgentStreamEvent =
  | {
      type: 'lifecycle';
      name: string;
      data?: Record<string, unknown>;
    }
  | {
      type: 'answer_delta';
      delta: string;
    }
  | {
      type: 'final';
      response: PythonAgenticResponse;
    }
  | {
      type: 'error';
      error: {
        code?: string;
        message: string;
      };
    }
  | {
      type: 'done';
    };
