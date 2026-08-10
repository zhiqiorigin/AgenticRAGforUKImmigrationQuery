/**
 * SSE Connection Manager — reconnection lifecycle, dedup, and idle-timeout detection.
 *
 * Wraps `fetchEventSource` with a manual retry loop so we control when and how
 * reconnection happens. Each attempt sends the same `run_id`, which triggers the
 * backend's built-in event replay (see `_stream_agentic_query`). Replayed events
 * are filtered client-side via `eventDedup`.
 */

import { fetchEventSource } from '@microsoft/fetch-event-source'
import { parseChatStreamEvent, type ChatStreamEvent } from './streamParser'
import { computeRetryDecision, type RetryStrategyConfig } from './sseRetryStrategy'
import { createDedupState, shouldDropEvent, recordEvent } from './eventDedup'
import type { ConnectionStatus } from '../../types/api'

// ── Types ───────────────────────────────────────────────────────────────────

export type StreamRequest = {
  url: string
  /** Builds a request body for each connection attempt from the last applied event. */
  bodyForAttempt: (afterSequence: number) => string
  headers: Record<string, string>
  runId: string
  signal: AbortSignal
  onEvent: (event: ChatStreamEvent) => void
  onStatusChange: (status: ConnectionStatus, attempt?: number) => void
}

export type ConnectionManagerConfig = {
  retry: Partial<RetryStrategyConfig>
  /** Milliseconds without any SSE event before triggering a proactive reconnect. */
  idleTimeoutMs: number
}

// ── Defaults ────────────────────────────────────────────────────────────────

const DEFAULT_CONFIG: ConnectionManagerConfig = {
  retry: {
    maxReconnectAttempts: 8,
    baseDelayMs: 500,
    maxDelayMs: 30_000,
    backoffMultiplier: 2,
    jitterFactor: 0.3,
  },
  idleTimeoutMs: 25_000,
}

// ── Error class ─────────────────────────────────────────────────────────────

export class NonRetryableStreamError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'NonRetryableStreamError'
  }
}

// ── Helpers ─────────────────────────────────────────────────────────────────

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

// ── Core ────────────────────────────────────────────────────────────────────

/**
 * Start a managed SSE stream with automatic reconnection and deduplication.
 *
 * The stream will automatically reconnect when the connection drops mid-stream,
 * using the same `run_id` so the backend replays stored events. Replayed events
 * are deduplicated client-side before reaching the `onEvent` callback.
 *
 * Reconnection stops when:
 * - A terminal event (final / error) is received
 * - The user aborts via `signal`
 * - Max retry attempts are exhausted
 * - A non-retryable error occurs (HTTP 4xx, wrong content-type)
 */
export async function startManagedStream(
  request: StreamRequest,
  config: Partial<ConnectionManagerConfig> = {},
): Promise<void> {
  const cfg = { ...DEFAULT_CONFIG, ...config, retry: { ...DEFAULT_CONFIG.retry, ...config.retry } }
  const dedupState = createDedupState()

  let reconnectAttempt = 0
  let terminalEventReceived = false
  let currentStatus: ConnectionStatus = 'idle'

  // Idle timeout tracking
  let lastEventAt = performance.now()
  let idleTimer: ReturnType<typeof setInterval> | undefined

  function startIdleTimer() {
    stopIdleTimer()
    idleTimer = setInterval(() => {
      if (currentStatus !== 'connected') return
      if (terminalEventReceived) {
        stopIdleTimer()
        return
      }
      if (performance.now() - lastEventAt > cfg.idleTimeoutMs) {
        // Connection appears stalled — the underlying fetch will eventually
        // time out, but we proactively close to trigger a faster reconnect.
        stopIdleTimer()
        // The onerror handler will fire when the fetch is aborted.
        // We use an internal abort to trigger reconnection without cancelling
        // the overall operation.
        internalAbortController.abort()
      }
    }, 5_000)
  }

  function stopIdleTimer() {
    if (idleTimer !== undefined) {
      clearInterval(idleTimer)
      idleTimer = undefined
    }
  }

  function setStatus(status: ConnectionStatus, attempt?: number) {
    currentStatus = status
    request.onStatusChange(status, attempt)
  }

  // We use an internal AbortController for proactive reconnection (idle timeout).
  // The outer signal (user cancel) takes precedence.
  let internalAbortController = new AbortController()

  // Combine the outer signal with our internal one.
  function createCombinedSignal(): AbortSignal {
    // If the outer signal is already aborted, just use it.
    if (request.signal.aborted) return request.signal

    // Listen for outer abort → forward to internal
    const onOuterAbort = () => internalAbortController.abort()
    request.signal.addEventListener('abort', onOuterAbort, { once: true })

    return internalAbortController.signal
  }

  // ── Single connection attempt ──────────────────────────────────────────

  async function attemptOnce(): Promise<void> {
    internalAbortController = new AbortController()
    const signal = createCombinedSignal()

    // These track state within this single attempt
    let attemptTerminalReceived = false

    await fetchEventSource(request.url, {
      method: 'POST',
      signal,
      openWhenHidden: true,
      headers: request.headers,
      // A reconnect asks the server only for events that have not reached the
      // UI. The dedup layer below remains a safety net for overlap/races.
      body: request.bodyForAttempt(dedupState.lastAgentSequence),
      async onopen(response) {
        if (!response.ok) {
          const message =
            response.status >= 500
              ? 'The assistant service is temporarily unavailable.'
              : `The assistant request was rejected (${response.status}).`
          throw new NonRetryableStreamError(message)
        }
        const contentType = response.headers.get('content-type')
        if (!contentType?.startsWith('text/event-stream')) {
          throw new NonRetryableStreamError(
            'The assistant returned an invalid streaming response.',
          )
        }
        // Connection established — reset retry counter since we got through
        reconnectAttempt = 0
        setStatus('connected')
        startIdleTimer()
      },
      onmessage(message) {
        lastEventAt = performance.now()

        const parsed = parseChatStreamEvent(message.event, message.data)
        if (!parsed) return

        // Dedup: drop replayed events from a previous connection
        if (shouldDropEvent(dedupState, parsed)) return
        recordEvent(dedupState, parsed)

        // Detect terminal events
        if (parsed.type === 'final' || parsed.type === 'error') {
          attemptTerminalReceived = true
          terminalEventReceived = true
        }

        request.onEvent(parsed)
      },
      onclose() {
        stopIdleTimer()
        if (!attemptTerminalReceived && !terminalEventReceived) {
          // Server closed the stream without sending a terminal event.
          // Treat as a dropped connection and trigger reconnect.
          throw new Error(
            'The live response connection was interrupted. Please wait while we reconnect.',
          )
        }
        // Normal completion (terminal event was received in this or prior attempt)
        if (!attemptTerminalReceived && terminalEventReceived) {
          // This happens when the backend replays a completed stream —
          // terminal was already received in a prior attempt.
          request.onEvent({ type: 'done' })
        }
      },
      onerror(error) {
        stopIdleTimer()

        // User-initiated cancellation — stop immediately
        if (request.signal.aborted) {
          throw error
        }

        // Non-retryable errors (HTTP 4xx, wrong content-type, etc.)
        if (error instanceof NonRetryableStreamError) {
          throw error
        }

        // If we haven't exhausted retries, signal that we want to retry.
        // We throw here so fetchEventSource rejects; our retry loop catches it.
        const decision = computeRetryDecision(reconnectAttempt, cfg.retry)
        if (decision.shouldRetry) {
          // We'll handle the retry in our outer loop. Throw so fetchEventSource
          // doesn't try its own retry.
          throw error
        }

        // Max retries exhausted — give up
        throw error
      },
    })
  }

  // ── Retry loop ─────────────────────────────────────────────────────────

  setStatus('connecting')

  while (true) {
    try {
      await attemptOnce()
      // Success — stream completed normally
      setStatus('done')
      return
    } catch (error) {
      stopIdleTimer()

      // User cancelled — exit cleanly
      if (request.signal.aborted) {
        setStatus('done')
        return
      }

      // Non-retryable — fail immediately
      if (error instanceof NonRetryableStreamError) {
        setStatus('failed')
        throw error
      }

      // Check if we should retry
      const decision = computeRetryDecision(reconnectAttempt, cfg.retry)
      if (!decision.shouldRetry) {
        setStatus('failed')
        throw error
      }

      // Enter reconnecting state and wait
      reconnectAttempt += 1
      setStatus('reconnecting', reconnectAttempt)
      await sleep(decision.delayMs)

      // If the user aborted while we were waiting, stop
      if (request.signal.aborted) {
        setStatus('done')
        return
      }
    }
  }
}
