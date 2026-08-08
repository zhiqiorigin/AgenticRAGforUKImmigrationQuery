import { GatewayTimeoutException } from '@nestjs/common';
import { PythonBackendClient } from '../python/python-backend.client';
import { HealthService } from './health.service';

describe('HealthService', () => {
  it('returns BFF process health', () => {
    const service = new HealthService({} as PythonBackendClient);

    expect(service.bffHealth()).toMatchObject({
      status: 'ok',
      service: 'uk-visa-helper-bff',
    });
  });

  it('returns reachable Python upstream health', async () => {
    const pythonBackend = {
      get: jest.fn().mockResolvedValue({ status: 'healthy' }),
      circuitStatus: jest.fn().mockReturnValue({
        requestBreaker: { opened: false, halfOpen: false, closed: true },
        streamBreaker: { opened: false, halfOpen: false, closed: true },
      }),
    } as unknown as PythonBackendClient;
    const service = new HealthService(pythonBackend);

    await expect(service.pythonHealth()).resolves.toMatchObject({
      status: 'ok',
      service: 'python',
      reachable: true,
      upstream: { status: 'healthy' },
    });
    expect(pythonBackend.get).toHaveBeenCalledWith('/health', undefined, {
      timeoutMs: 2000,
    });
  });

  it('returns degraded Python health on timeout without throwing', async () => {
    const pythonBackend = {
      get: jest.fn().mockRejectedValue(
        new GatewayTimeoutException({
          code: 'timeout',
          message: 'Python backend request timed out',
        }),
      ),
      circuitStatus: jest.fn().mockReturnValue({
        requestBreaker: { opened: false, halfOpen: false, closed: true },
        streamBreaker: { opened: false, halfOpen: false, closed: true },
      }),
    } as unknown as PythonBackendClient;
    const service = new HealthService(pythonBackend);

    await expect(service.pythonHealth()).resolves.toMatchObject({
      status: 'degraded',
      service: 'python',
      reachable: false,
      error: {
        code: 'timeout',
      },
    });
  });
});
