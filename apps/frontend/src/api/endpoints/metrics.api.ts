import type { MetricsSnapshot } from '../../types/api'
import { getBffMonitoring } from './monitoring.api'

export function getBffMetrics(signal?: AbortSignal) {
  return getBffMonitoring(signal) as Promise<MetricsSnapshot>
}
