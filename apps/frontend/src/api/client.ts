const API_BASE = import.meta.env.VITE_BFF_URL ?? 'http://localhost:3001/api'

export async function apiRequest<T>(
  path: string,
  options: { method?: string; body?: unknown } = {},
): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    method: options.method ?? 'GET',
    headers: options.body ? { 'content-type': 'application/json' } : undefined,
    body: options.body ? JSON.stringify(options.body) : undefined,
  })
  const payload = await response.json()

  if (!response.ok) {
    throw new Error(payload?.message ?? 'Request failed')
  }

  return (payload?.data ?? payload) as T
}
