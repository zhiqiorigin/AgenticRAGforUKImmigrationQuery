import { axiosClient } from '../axiosClient'
import type { MetricsSnapshot } from '../../types/api'

export function getBffMetrics(signal?: AbortSignal) {
  return axiosClient.get<MetricsSnapshot, MetricsSnapshot>('/bff/metrics', { signal })
}
