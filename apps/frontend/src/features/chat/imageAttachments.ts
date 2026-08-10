/**
 * Chat image preparation utilities.
 *
 * Images are compressed client-side BEFORE upload to reduce transfer size.
 * The compressed Blob is uploaded via multipart to `POST /api/chat/images`,
 * and the server returns a fileId + url that is sent as `attachmentIds`
 * in the chat request.
 */

import type { ChatImageAttachment } from '../../types/api'

export const MAX_CHAT_IMAGES = 4
export const MAX_CHAT_IMAGE_BYTES = 4 * 1024 * 1024
export const MAX_CHAT_TOTAL_IMAGE_BYTES = 8 * 1024 * 1024
const MAX_SOURCE_IMAGE_BYTES = 12 * 1024 * 1024
const MAX_IMAGE_EDGE = 1600
const SUPPORTED_TYPES = new Set(['image/jpeg', 'image/png', 'image/webp'])

export class ChatImageError extends Error {}

/** A prepared image ready for upload — metadata + compressed Blob. */
export type PreparedImage = {
  name: string
  mediaType: ChatImageAttachment['mediaType']
  blob: Blob
  size: number
  width?: number
  height?: number
}

function loadImage(file: File) {
  return new Promise<HTMLImageElement>((resolve, reject) => {
    const image = new Image()
    const url = URL.createObjectURL(file)
    image.onload = () => {
      URL.revokeObjectURL(url)
      resolve(image)
    }
    image.onerror = () => {
      URL.revokeObjectURL(url)
      reject(new ChatImageError(`Could not read ${file.name}.`))
    }
    image.src = url
  })
}

function canvasBlob(canvas: HTMLCanvasElement, mediaType: ChatImageAttachment['mediaType']) {
  return new Promise<Blob>((resolve, reject) => {
    const outputType = mediaType === 'image/png' ? 'image/webp' : mediaType
    canvas.toBlob(
      (blob) => (blob ? resolve(blob) : reject(new ChatImageError('Could not prepare the image.'))),
      outputType,
      0.86,
    )
  })
}

async function prepareImage(file: File): Promise<PreparedImage> {
  if (!SUPPORTED_TYPES.has(file.type)) {
    throw new ChatImageError('Only PNG, JPEG, and WebP images are supported.')
  }
  if (file.size > MAX_SOURCE_IMAGE_BYTES) {
    throw new ChatImageError(`${file.name} is larger than 12 MB.`)
  }

  const image = await loadImage(file)
  const scale = Math.min(1, MAX_IMAGE_EDGE / Math.max(image.naturalWidth, image.naturalHeight))
  const width = Math.max(1, Math.round(image.naturalWidth * scale))
  const height = Math.max(1, Math.round(image.naturalHeight * scale))
  const canvas = document.createElement('canvas')
  canvas.width = width
  canvas.height = height
  const context = canvas.getContext('2d')
  if (!context) throw new ChatImageError('Image processing is unavailable in this browser.')
  context.drawImage(image, 0, 0, width, height)

  const blob = await canvasBlob(canvas, file.type as ChatImageAttachment['mediaType'])
  if (blob.size > MAX_CHAT_IMAGE_BYTES) {
    throw new ChatImageError(`${file.name} is still larger than 4 MB after compression.`)
  }
  return {
    name: file.name.slice(0, 160),
    mediaType: blob.type as ChatImageAttachment['mediaType'],
    blob,
    size: blob.size,
    width,
    height,
  }
}

export async function prepareChatImages(
  files: File[],
  availableSlots: number,
): Promise<PreparedImage[]> {
  const images = files.filter((file) => file.type.startsWith('image/'))
  if (!images.length) throw new ChatImageError('Choose a PNG, JPEG, or WebP image.')
  if (images.length > availableSlots) {
    throw new ChatImageError(`You can attach up to ${MAX_CHAT_IMAGES} images per message.`)
  }
  const prepared = await Promise.all(images.map(prepareImage))
  if (prepared.reduce((total, image) => total + image.size, 0) > MAX_CHAT_TOTAL_IMAGE_BYTES) {
    throw new ChatImageError('Images may use up to 8 MB per message after compression.')
  }
  return prepared
}
