import { axiosClient } from '../axiosClient'
import type { BffHealth, PythonHealth } from '../../types/api'

export function getBffHealth(signal?: AbortSignal) {
  return axiosClient.get<BffHealth, BffHealth>('/bff/health', { signal })
}

export function getPythonHealth(signal?: AbortSignal) {
  return axiosClient.get<PythonHealth, PythonHealth>('/python/health', { signal })
}
