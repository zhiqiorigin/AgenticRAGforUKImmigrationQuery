import { PythonBackendClient } from '../python/python-backend.client';
import { ImportRunsService } from './import-runs.service';

describe('ImportRunsService', () => {
  it('proxies read-only import run list to Python', async () => {
    const pythonBackend = {
      get: jest.fn().mockResolvedValue({ items: [], total: 0 }),
    } as unknown as PythonBackendClient;
    const service = new ImportRunsService(pythonBackend);

    await expect(service.list({ limit: 10, offset: 5 })).resolves.toEqual({
      items: [],
      total: 0,
    });
    expect(pythonBackend.get).toHaveBeenCalledWith('/api/import-runs', {
      skip: 5,
      limit: 10,
    });
  });
});
