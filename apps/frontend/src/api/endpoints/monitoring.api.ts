import { axiosClient } from '../axiosClient'
import type { MonitoringSnapshot } from '../../types/api'

export function getBffMonitoring(signal?: AbortSignal) {
  return axiosClient.get<MonitoringSnapshot, MonitoringSnapshot>('/bff/monitoring', { signal })
}

export function getLegacyBffMetrics(signal?: AbortSignal) {
  return axiosClient.get<MonitoringSnapshot, MonitoringSnapshot>('/bff/metrics', { signal })
}
