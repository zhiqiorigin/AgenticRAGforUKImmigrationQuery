import { useEffect, useRef } from 'react'
import { usePortalStore } from '../portal.store'

const SPACER_HEIGHT_VH = 600 // 6 acts × 100vh each
const PROGRESS_EPSILON = 0.0005

/**
 * Creates a 600vh spacer div and maps window scroll position to 0→1 progress.
 * Stores the progress in the Zustand portal store so all components can read it.
 */
export function useScrollProgress() {
  const setProgress = usePortalStore((s) => s.setProgress)
  const spacerRef = useRef<HTMLDivElement | null>(null)
  const frameRef = useRef(0)
  const lastProgressRef = useRef(-1)

  // Create the spacer div once
  useEffect(() => {
    const spacer = document.createElement('div')
    spacer.className = 'portal-scroll-spacer'
    spacer.style.height = `${SPACER_HEIGHT_VH}vh`
    spacer.style.width = '100%'
    spacer.style.pointerEvents = 'none'
    // IMPORTANT: must be in-flow (not absolute) to create scroll height
    spacer.style.position = 'relative'
    spacer.style.zIndex = '-1'
    spacer.style.flexShrink = '0'
    document.body.appendChild(spacer)
    spacerRef.current = spacer

    return () => {
      spacer.remove()
      spacerRef.current = null
    }
  }, [])

  // Track scroll and compute progress
  useEffect(() => {
    const update = () => {
      frameRef.current = 0

      const scrollTop = window.scrollY || document.documentElement.scrollTop
      const docHeight = document.documentElement.scrollHeight - window.innerHeight
      const progress = docHeight > 0
        ? Math.min(1, Math.max(0, scrollTop / docHeight))
        : 0

      if (Math.abs(progress - lastProgressRef.current) > PROGRESS_EPSILON) {
        lastProgressRef.current = progress
        setProgress(progress)
      }
    }

    const requestUpdate = () => {
      if (!frameRef.current) {
        frameRef.current = requestAnimationFrame(update)
      }
    }

    // Override body overflow to allow scrolling
    const prevOverflow = document.body.style.overflow
    const prevHeight = document.body.style.height
    document.body.style.overflow = 'auto'
    document.body.style.height = 'auto'
    document.documentElement.style.overflow = 'auto'
    document.documentElement.style.height = 'auto'

    const root = document.getElementById('root')
    const prevRootOverflow = root?.style.overflow
    const prevRootHeight = root?.style.height
    if (root) {
      root.style.overflow = 'visible'
      root.style.height = 'auto'
    }

    update()
    window.addEventListener('scroll', requestUpdate, { passive: true })
    window.addEventListener('resize', requestUpdate)

    return () => {
      window.removeEventListener('scroll', requestUpdate)
      window.removeEventListener('resize', requestUpdate)
      if (frameRef.current) cancelAnimationFrame(frameRef.current)

      // Restore original styles
      document.body.style.overflow = prevOverflow
      document.body.style.height = prevHeight
      document.documentElement.style.overflow = 'hidden'
      document.documentElement.style.height = ''
      if (root) {
        root.style.overflow = prevRootOverflow || ''
        root.style.height = prevRootHeight || ''
      }
    }
  }, [setProgress])

  return spacerRef
}
