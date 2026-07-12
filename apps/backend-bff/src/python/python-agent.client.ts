import { Injectable } from '@nestjs/common';
import { PythonBackendClient, PythonRequestOptions } from './python-backend.client';
import { PythonAgenticRequest } from './dto/python-agentic-request.dto';
import { PythonAgenticResponse } from './dto/python-agentic-response.dto';
import { PythonAgentStreamEvent } from './dto/python-stream-event.dto';

@Injectable()
export class PythonAgentClient {
  constructor(private readonly pythonBackend: PythonBackendClient) {}

  agentic(
    payload: PythonAgenticRequest,
    options: PythonRequestOptions = {},
  ): Promise<PythonAgenticResponse> {
    return this.pythonBackend.post<PythonAgenticResponse>(
      '/api/chat/agentic',
      payload,
      options,
    );
  }

  streamAgentic(
    payload: PythonAgenticRequest,
    options: PythonRequestOptions = {},
  ): AsyncGenerator<PythonAgentStreamEvent> {
    return this.pythonBackend.stream<PythonAgentStreamEvent>(
      '/api/chat/agentic/stream',
      payload,
      options,
    );
  }
}
