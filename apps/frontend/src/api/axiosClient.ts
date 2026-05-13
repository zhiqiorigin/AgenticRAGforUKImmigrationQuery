import axios, { AxiosError } from 'axios'

const API_BASE = import.meta.env.VITE_BFF_URL ?? 'http://localhost:3001/api'

export type ApiError = {
  type: 'network' | 'timeout' | 'server' | 'business' | 'unauthorized'
  message: string
  status?: number
  code?: string
  traceId?: string
  detail?: unknown
}

export const axiosClient = axios.create({
  baseURL: API_BASE,
  timeout: 30000,
  headers: {
    'content-type': 'application/json',
  },
})

axiosClient.interceptors.response.use(
  (response) => response.data?.data ?? response.data,
  (error: AxiosError<{ message?: string; code?: string; traceId?: string }>) => {
    const status = error.response?.status
    const payload = error.response?.data
    const apiError: ApiError = {
      type: error.code === 'ECONNABORTED'
        ? 'timeout'
        : status === 401
          ? 'unauthorized'
          : status && status >= 500
            ? 'server'
            : status
              ? 'business'
              : 'network',
      message: payload?.message ?? error.message ?? 'Request failed',
      status,
      code: payload?.code ?? error.code,
      traceId: payload?.traceId ?? error.response?.headers?.['x-trace-id'],
      detail: payload,
    }

    return Promise.reject(apiError)
  },
)
