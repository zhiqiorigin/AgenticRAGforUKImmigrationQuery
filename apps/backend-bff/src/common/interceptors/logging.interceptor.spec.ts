import { Logger } from '@nestjs/common';
import type { CallHandler, ExecutionContext } from '@nestjs/common';
import { firstValueFrom, of } from 'rxjs';
import { LoggingInterceptor } from './index';

describe('LoggingInterceptor privacy', () => {
  it('does not log request or response bodies', async () => {
    const log = jest
      .spyOn(Logger.prototype, 'log')
      .mockImplementation(() => undefined);
    const context = {
      switchToHttp: () => ({
        getRequest: () => ({
          method: 'POST',
          url: '/chat',
          body: { question: 'private question' },
          headers: {},
          requestId: 'req-1',
        }),
      }),
    } as unknown as ExecutionContext;
    await firstValueFrom(
      new LoggingInterceptor().intercept(context, {
        handle: () => of({ answer: 'private answer' }),
      } as CallHandler),
    );
    const serialized = JSON.stringify(log.mock.calls);
    expect(serialized).not.toContain('private question');
    expect(serialized).not.toContain('private answer');
    log.mockRestore();
  });
});
