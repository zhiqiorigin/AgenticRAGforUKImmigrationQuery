/**
 * Retry strategy utilities for SSE reconnection.
 *
 * Implements exponential backoff with decorrelated jitter to avoid
 * thundering-herd problems when many clients reconnect simultaneously.
 */

export type RetryStrategyConfig = {
  /** Maximum number of reconnection attempts. Default: 8 */
  maxReconnectAttempts: number
  /** Base delay in milliseconds before the first retry. Default: 500 */
  baseDelayMs: number
  /** Maximum delay cap in milliseconds. Default: 30000 */
  maxDelayMs: number
  /** Multiplicative factor for each subsequent attempt. Default: 2 */
  backoffMultiplier: number
  /**
   * Jitter factor (0–1). 0 = no jitter, 1 = full jitter (0%–100% of delay).
   * Default: 0.3 — delays stay within 70%–100% of the exponential schedule.
   */
  jitterFactor: number
}

export type RetryDecision = {
  /** Whether another retry is allowed. */
  shouldRetry: boolean
  /** Milliseconds to wait before the next attempt. 0 if shouldRetry is false. */
  delayMs: number
}

const DEFAULTS: RetryStrategyConfig = {
  maxReconnectAttempts: 8,
  baseDelayMs: 500,
  maxDelayMs: 30_000,
  backoffMultiplier: 2,
  jitterFactor: 0.3,
}

/**
 * Compute the retry decision for a given attempt count.
 *
 * Uses decorrelated jitter — keeps some of the exponential curve while
 * adding enough randomness to spread reconnection attempts across time.
 *
 * Delay sequence (typical with defaults):
 *   attempt 0 → 350–500ms
 *   attempt 1 → 700–1000ms
 *   attempt 2 → 1400–2000ms
 *   ...
 *   attempt 7 → 21000–30000ms (capped)
 *
 * @param attemptCount — 0-indexed attempt number (0 = first retry)
 * @param config — optional overrides for any of the defaults
 */
export function computeRetryDecision(
  attemptCount: number,
  config: Partial<RetryStrategyConfig> = {},
): RetryDecision {
  const {
    maxReconnectAttempts,
    baseDelayMs,
    maxDelayMs,
    backoffMultiplier,
    jitterFactor,
  } = { ...DEFAULTS, ...config }

  if (attemptCount >= maxReconnectAttempts) {
    return { shouldRetry: false, delayMs: 0 }
  }

  // Exponential growth: baseDelay * multiplier^attempt, capped at maxDelay
  const exponentialDelay = Math.min(
    maxDelayMs,
    baseDelayMs * Math.pow(backoffMultiplier, attemptCount),
  )

  // Decorrelated jitter: delay stays within (1-jitterFactor)–100% of exponential.
  // jitterFactor = 0.3 → 70%–100% of exponentialDelay
  // jitterFactor = 1.0 → 0%–100% (full jitter)
  const jitteredDelay =
    exponentialDelay * (1 - jitterFactor + Math.random() * jitterFactor)

  return {
    shouldRetry: true,
    delayMs: Math.round(jitteredDelay),
  }
}

/**
 * Determine whether a retry should be attempted based on the error context.
 *
 * @param attemptCount — current retry attempt (0-indexed)
 * @param maxAttempts — maximum allowed attempts
 * @param isAborted — whether the user has cancelled the stream
 * @param isNonRetryable — whether the error is permanently non-retryable
 */
export function shouldAttemptRetry(
  attemptCount: number,
  maxAttempts: number,
  isAborted: boolean,
  isNonRetryable: boolean,
): boolean {
  if (isAborted) return false
  if (isNonRetryable) return false
  return attemptCount < maxAttempts
}
