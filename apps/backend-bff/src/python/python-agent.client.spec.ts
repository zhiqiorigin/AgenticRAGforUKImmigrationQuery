import { PythonBackendClient } from './python-backend.client';
import { PythonAgentClient } from './python-agent.client';

describe('PythonAgentClient', () => {
  it('uses the Python agentic endpoint for non-streaming queries', async () => {
    const backend = {
      post: jest.fn().mockResolvedValue({ answer: 'ok' }),
    } as unknown as PythonBackendClient;
    const client = new PythonAgentClient(backend);

    await expect(client.agentic({ question: 'q' })).resolves.toEqual({
      answer: 'ok',
    });
    expect(backend.post).toHaveBeenCalledWith('/api/chat/agentic', {
      question: 'q',
    }, {});
  });

  it('uses the Python agentic stream endpoint for streaming queries', () => {
    const stream = (async function* () {
      yield { type: 'done' };
    })();
    const backend = {
      stream: jest.fn().mockReturnValue(stream),
    } as unknown as PythonBackendClient;
    const client = new PythonAgentClient(backend);

    expect(client.streamAgentic({ question: 'q' })).toBe(stream);
    expect(backend.stream).toHaveBeenCalledWith('/api/chat/agentic/stream', {
      question: 'q',
    }, {});
  });
});
