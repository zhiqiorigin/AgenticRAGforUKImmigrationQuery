/**
 * Event deduplication for SSE reconnection.
 *
 * When the client reconnects with the same run_id, the backend replays all
 * previously stored events. This module provides a ring-buffer-based filter
 * to silently drop duplicate events before they reach the store.
 */

import type { ChatStreamEvent } from './streamParser'

/** Maximum entries in the ring buffer. The backend stores up to 512 events per run. */
const RING_CAPACITY = 64

export type DedupState = {
  /** Last agent-event sequence number seen for the current runId. */
  lastAgentSequence: number
  /**
   * Keys of recently seen non-agent events (ring buffer).
   * Stored inline for zero-allocation lookups.
   */
  seenEventKeys: string[]
  /** Write cursor into seenEventKeys. */
  ringCursor: number
  /** Whether the ring buffer has wrapped at least once. */
  ringFull: boolean
  /** Whether a terminal event (final / error) has already been received. */
  terminalReceived: boolean
}

/**
 * Create a fresh dedup state for a new run.
 */
export function createDedupState(): DedupState {
  return {
    lastAgentSequence: -1,
    seenEventKeys: new Array<string>(RING_CAPACITY),
    ringCursor: 0,
    ringFull: false,
    terminalReceived: false,
  }
}

/**
 * Generate a stable key for a non-agent event. Used for dedup lookups.
 */
export function generateEventKey(type: string, discriminator: string): string {
  return `${type}::${discriminator}`
}

/**
 * Check whether an event key already exists in the ring buffer.
 */
function keyExists(state: DedupState, key: string): boolean {
  const limit = state.ringFull ? RING_CAPACITY : state.ringCursor
  for (let i = 0; i < limit; i += 1) {
    if (state.seenEventKeys[i] === key) return true
  }
  return false
}

/**
 * Insert a key into the ring buffer, advancing the cursor.
 */
function insertKey(state: DedupState, key: string): void {
  state.seenEventKeys[state.ringCursor] = key
  state.ringCursor = (state.ringCursor + 1) % RING_CAPACITY
  if (state.ringCursor === 0) state.ringFull = true
}

/**
 * Determine whether an event should be dropped as a duplicate.
 *
 * Dedup strategy per event type:
 * - PublicAgentEvent (has schemaVersion + sequence): sequence-based dedup
 * - progress: stage-based dedup (only the latest per stage is kept)
 * - message_delta: content-hash-based dedup
 * - final / error / done: terminal-event dedup
 *
 * @returns true if the event SHOULD be dropped (is a duplicate)
 */
export function shouldDropEvent(state: DedupState, event: ChatStreamEvent): boolean {
  // Agent events: dedup by sequence number
  if ('schemaVersion' in event && event.schemaVersion === 'agent-event.v1') {
    if (event.sequence <= state.lastAgentSequence) return true
    return false
  }

  // Terminal events: only process the first one
  if (event.type === 'final' || event.type === 'error' || event.type === 'done') {
    if (state.terminalReceived) return true
    return false
  }

  // progress events: dedup by stage — only the most recent per stage matters
  if (event.type === 'progress') {
    const key = generateEventKey('progress', event.stage)
    if (keyExists(state, key)) return true
    return false
  }

  // message_delta: dedup by content hash
  if (event.type === 'message_delta') {
    const key = generateEventKey('delta', hashString(event.delta))
    if (keyExists(state, key)) return true
    return false
  }

  return false
}

/**
 * Record that an event has been successfully processed.
 * Updates the dedup state in place so future duplicates are detected.
 */
export function recordEvent(state: DedupState, event: ChatStreamEvent): void {
  // Agent events: track the highest sequence
  if ('schemaVersion' in event && event.schemaVersion === 'agent-event.v1') {
    if (event.sequence > state.lastAgentSequence) {
      state.lastAgentSequence = event.sequence
    }
    return
  }

  // Terminal events: mark as received
  if (event.type === 'final' || event.type === 'error' || event.type === 'done') {
    state.terminalReceived = true
    return
  }

  // progress events: record by stage
  if (event.type === 'progress') {
    const key = generateEventKey('progress', event.stage)
    insertKey(state, key)
    return
  }

  // message_delta: record by content hash
  if (event.type === 'message_delta') {
    const key = generateEventKey('delta', hashString(event.delta))
    insertKey(state, key)
    // No return — fall through is safe since this is the last case
  }
}

/**
 * Simple non-cryptographic string hash for generating dedup keys.
 * djb2 — fast, deterministic, good enough distribution for our ring buffer.
 */
function hashString(value: string): string {
  let hash = 5381
  for (let i = 0; i < value.length; i += 1) {
    hash = ((hash << 5) + hash + value.charCodeAt(i)) | 0
  }
  return String(hash >>> 0)
}
