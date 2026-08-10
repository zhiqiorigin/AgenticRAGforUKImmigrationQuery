import { useEffect, useRef } from 'react'
import { usePortalStore } from '../portal.store'

/**
 * Tracks mouse position on the whole window and stores normalized
 * coordinates (-1 to 1) in the portal store.
 *
 * Used by SceneRoot for 3D parallax and overlay components for
 * subtle text movement.
 */
export function useMouseParallax() {
  const setMouse = usePortalStore((s) => s.setMouse)
  const frameRef = useRef(0)

  useEffect(() => {
    const canHover = window.matchMedia('(hover: hover) and (pointer: fine)').matches
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches

    if (!canHover || reduceMotion) return undefined

    const handleMove = (e: PointerEvent) => {
      if (frameRef.current) return
      frameRef.current = requestAnimationFrame(() => {
        frameRef.current = 0
        const x = (e.clientX / window.innerWidth) * 2 - 1  // -1 → 1
        const y = -(e.clientY / window.innerHeight) * 2 + 1 // -1 → 1
        setMouse(x, y)
      })
    }

    window.addEventListener('pointermove', handleMove, { passive: true })
    return () => {
      window.removeEventListener('pointermove', handleMove)
      if (frameRef.current) cancelAnimationFrame(frameRef.current)
    }
  }, [setMouse])
}
