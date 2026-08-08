import { useEffect, useRef } from 'react'
import { usePortalStore } from '../portal.store'
import type { QualityTier } from '../portal.types'

const FPS_SAMPLE_WINDOW = 60
const DEGRADE_THRESHOLD_LOW = 30   // fps
const DEGRADE_THRESHOLD_MED = 45   // fps
const DEGRADE_HOLD_SECONDS = 3     // seconds of sustained low fps before degrading

/**
 * Monitors frame rate via requestAnimationFrame timing.
 * After DEGRADE_HOLD_SECONDS of sustained low FPS, auto-degrades
 * quality tier to maintain smooth experience.
 */
export function usePerformanceGuard() {
  const qualityTier = usePortalStore((s) => s.qualityTier)
  const setQualityTier = usePortalStore((s) => s.setQualityTier)
  const fpsHistoryRef = useRef<number[]>([])
  const lastTimeRef = useRef(0) // initialised lazily in the effect below
  const lowFpsStartRef = useRef(0)
  const frameRef = useRef(0)

  useEffect(() => {
    // Skip monitoring if already degraded or WebGL unavailable
    if (qualityTier === 'low') return undefined

    const hasWebGL = (() => {
      try {
        const c = document.createElement('canvas')
        return !!(c.getContext('webgl2') || c.getContext('webgl'))
      } catch { return false }
    })()

    if (!hasWebGL) {
      setQualityTier('low')
      return undefined
    }

    const measure = () => {
      const now = performance.now()
      const delta = now - lastTimeRef.current
      lastTimeRef.current = now

      if (delta > 0) {
        const fps = 1000 / delta
        const history = fpsHistoryRef.current
        history.push(fps)
        if (history.length > FPS_SAMPLE_WINDOW) history.shift()

        const avgFps = history.reduce((a, b) => a + b, 0) / history.length

        if (history.length >= FPS_SAMPLE_WINDOW) {
          const tier = getTier(avgFps)
          if (tier && tier !== qualityTier) {
            lowFpsStartRef.current = (tier === 'medium' || tier === 'low') ? lowFpsStartRef.current || now : 0
            if (now - lowFpsStartRef.current > DEGRADE_HOLD_SECONDS * 1000) {
              setQualityTier(tier)
            }
          } else {
            lowFpsStartRef.current = 0
          }
        }
      }

      frameRef.current = requestAnimationFrame(measure)
    }

    lastTimeRef.current = performance.now()
    frameRef.current = requestAnimationFrame(measure)
    return () => {
      if (frameRef.current) cancelAnimationFrame(frameRef.current)
    }
  }, [qualityTier, setQualityTier])
}

function getTier(avgFps: number): QualityTier | null {
  if (avgFps < DEGRADE_THRESHOLD_LOW) return 'low'
  if (avgFps < DEGRADE_THRESHOLD_MED) return 'medium'
  return null // stays at current tier
}
