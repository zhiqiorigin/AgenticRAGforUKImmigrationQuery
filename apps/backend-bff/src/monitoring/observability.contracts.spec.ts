import { sanitizeTelemetryDimensions } from './observability.contracts';

describe('observability contracts', () => {
  it('keeps only allow-listed low-cardinality dimensions', () => {
    expect(
      sanitizeTelemetryDimensions({
        route: '/workspace/:id',
        statusCode: 200,
        question: 'private',
        fileName: 'private.pdf',
        arbitrary: 'no',
      }),
    ).toEqual({ route: '/workspace/:id', statusCode: 200 });
  });

  it('bounds strings', () => {
    expect(
      String(
        sanitizeTelemetryDimensions({ operation: 'x'.repeat(300) }).operation,
      ),
    ).toHaveLength(120);
  });

  it('keeps numeric request duration without treating it as a token dimension', () => {
    expect(
      sanitizeTelemetryDimensions({ durationMs: 125, prompt: 'private' }),
    ).toEqual({ durationMs: 125 });
  });
});
