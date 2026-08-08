const API_BASE = import.meta.env.VITE_BFF_URL ?? 'http://localhost:3001/api'

type UploadResult = {
  fileId: string
  url: string
  originalName: string
  mimeType: string
  size: number
  width: number | null
  height: number | null
}

/**
 * The BFF returns API-root-relative media URLs so they can be stored in
 * conversation records. Resolve them against its origin, not API_BASE: the
 * latter already contains `/api`.
 */
export function resolveChatImageUrl(url: string): string {
  const browserOrigin = typeof window === 'undefined'
    ? 'http://localhost'
    : window.location.origin
  const bffOrigin = new URL(API_BASE, browserOrigin).origin
  return new URL(url, bffOrigin).toString()
}

/**
 * Upload a chat image via multipart form data.
 * Uses fetch() directly to avoid axios default Content-Type interference.
 */
export async function uploadChatImage(blob: Blob, fileName: string): Promise<UploadResult> {
  const formData = new FormData()
  formData.append('file', blob, fileName)

  const response = await fetch(`${API_BASE}/chat/images`, {
    method: 'POST',
    body: formData,
    // No Content-Type header — browser sets multipart boundary automatically
  })

  if (!response.ok) {
    const errorBody = await response.json().catch(() => ({}))
    throw new Error(
      (errorBody as { message?: string }).message
      ?? `Image upload failed (${response.status}).`,
    )
  }

  const result = await response.json() as UploadResult

  // Resolve relative URL to absolute (frontend port ≠ BFF port)
  return {
    fileId: result.fileId,
    url: resolveChatImageUrl(result.url),
    originalName: result.originalName ?? fileName,
    mimeType: result.mimeType,
    size: result.size,
    width: result.width,
    height: result.height,
  }
}

export async function deleteChatImage(fileId: string): Promise<void> {
  const response = await fetch(`${API_BASE}/chat/images/${fileId}`, {
    method: 'DELETE',
  })
  if (!response.ok && response.status !== 404) {
    throw new Error(`Image removal failed (${response.status}).`)
  }
}
