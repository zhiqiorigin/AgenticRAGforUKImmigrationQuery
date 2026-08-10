import type { SafeDimensions, TelemetryCorrelation, TelemetryEvent, TelemetryEventName, TelemetryFlushReason } from './contract'
import { sanitizeDimensions } from './privacy'
import { persistQueue, restoreQueue } from './queue-store'
import { batchSizeBytes, beaconBatch, postBatch } from './transport'

export type TelemetryConfig = {
  enabled: boolean
  endpoint: string
  maxQueueEvents: number
  maxBatchEvents: number
  maxBatchBytes: number
}

export class TelemetryClient {
  private readonly config: TelemetryConfig
  private queue: TelemetryEvent[]
  private flushing = false
  private readonly sessionId: string | undefined

  constructor(config: TelemetryConfig) {
    this.config = config
    this.queue = restoreQueue(config.maxQueueEvents, config.enabled)
    this.sessionId = this.getSessionId()
  }

  track(name: TelemetryEventName, dimensions?: SafeDimensions, correlation?: TelemetryCorrelation) {
    if (!this.config.enabled || !this.sessionId) return
    try {
      this.queue.push({
        eventId: crypto.randomUUID(),
        schemaVersion: 'telemetry.v1',
        name,
        occurredAt: new Date().toISOString(),
        sessionId: this.sessionId,
        requestId: correlation?.requestId,
        runId: correlation?.runId,
        dimensions: sanitizeDimensions(dimensions),
      })
      if (this.queue.length > this.config.maxQueueEvents) this.queue = this.queue.slice(-this.config.maxQueueEvents)
      this.persist()
      if (this.isBatchReady()) void this.flush('threshold')
    } catch {
      // Telemetry must remain fail-open.
    }
  }

  async flush(_reason: TelemetryFlushReason) {
    if (!this.config.enabled || this.flushing || !this.queue.length) return
    this.flushing = true
    const batch = this.takeBatch()
    try {
      await postBatch(this.config.endpoint, batch)
    } catch {
      this.queue = [...batch, ...this.queue].slice(0, this.config.maxQueueEvents)
      this.persist()
    } finally {
      this.flushing = false
    }
  }

  flushOnPageExit() {
    if (!this.config.enabled || !this.queue.length) return
    // Beacon is the browser-supported delivery path during unload. Send
    // complete bounded batches until its shared keepalive quota is exhausted.
    while (this.queue.length) {
      const batch = this.takeBatch()
      if (beaconBatch(this.config.endpoint, batch)) continue
      this.queue = [...batch, ...this.queue].slice(0, this.config.maxQueueEvents)
      this.persist()
      // Best-effort fallback for browsers without Beacon. This must not block
      // navigation and is intentionally not a retry loop.
      void this.flush('pagehide')
      return
    }
  }

  private isBatchReady() {
    return this.queue.length >= this.config.maxBatchEvents || batchSizeBytes(this.queue) >= this.config.maxBatchBytes
  }

  private takeBatch() {
    const batch: TelemetryEvent[] = []
    while (this.queue.length && batch.length < this.config.maxBatchEvents) {
      const next = this.queue[0]
      if (batch.length && batchSizeBytes([...batch, next]) > this.config.maxBatchBytes) break
      batch.push(this.queue.shift()!)
    }
    this.persist()
    return batch
  }

  private persist() {
    persistQueue(this.queue, this.config.enabled)
  }

  private getSessionId() {
    if (!this.config.enabled || typeof window === 'undefined') return undefined
    try {
      const key = 'ukvc.telemetry.session'
      const existing = sessionStorage.getItem(key)
      if (existing) return existing
      const value = crypto.randomUUID()
      sessionStorage.setItem(key, value)
      return value
    } catch {
      return undefined
    }
  }
}
