import { type RefObject, useEffect, useRef, useState } from 'react'
import type { JourneyStageId } from './landing.types'

const JOURNEY_PROGRESS_EPSILON = 0.004
const JOURNEY_TRACKING_FRAMES = 24

export function useActiveJourneyStage() {
  const [activeStage, setActiveStage] = useState<JourneyStageId>('facts')
  const [journeyProgress, setJourneyProgress] = useState(0)
  const [visibleStages, setVisibleStages] = useState<Set<JourneyStageId>>(() => new Set(['facts']))
  const stageRefs = useRef<Array<HTMLElement | null>>([])
  const listRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    const elements = stageRefs.current.filter(Boolean) as HTMLElement[]

    if (!elements.length) {
      return undefined
    }

    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((entry) => entry.isIntersecting)
          .sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0]

        const stageId = visible?.target.getAttribute('data-stage') as JourneyStageId | null

        if (stageId) {
          setActiveStage(stageId)
        }

        entries.forEach((entry) => {
          const entryStageId = entry.target.getAttribute('data-stage') as JourneyStageId | null

          if (entryStageId && entry.isIntersecting && entry.intersectionRatio > 0.26) {
            setVisibleStages((current) => new Set(current).add(entryStageId))
          }
        })
      },
      {
        root: null,
        rootMargin: '-28% 0px -42% 0px',
        threshold: [0.18, 0.34, 0.52, 0.7],
      },
    )

    elements.forEach((element) => observer.observe(element))

    return () => observer.disconnect()
  }, [])

  useEffect(() => {
    const list = listRef.current

    if (!list) {
      return undefined
    }

    const pageParent = list.closest('.lp-page')?.parentElement
    const scrollContainer = pageParent && pageParent.scrollHeight > pageParent.clientHeight ? pageParent : null
    let frame = 0
    let trackingFrame = 0
    let framesToTrack = 0
    let lastProgress = -1

    const updateProgress = () => {
      frame = 0

      const rect = list.getBoundingClientRect()
      const viewportAnchor = window.innerHeight * 0.52
      const scrollable = Math.max(1, rect.height - window.innerHeight * 0.32)
      const progress = Math.min(1, Math.max(0, (viewportAnchor - rect.top) / scrollable))

      list.style.setProperty('--journey-progress', progress.toFixed(4))

      if (Math.abs(progress - lastProgress) > JOURNEY_PROGRESS_EPSILON) {
        lastProgress = progress
        setJourneyProgress(progress)
      }
    }

    const trackProgress = () => {
      trackingFrame = 0
      updateProgress()

      if (framesToTrack > 0) {
        framesToTrack -= 1
        trackingFrame = requestAnimationFrame(trackProgress)
      }
    }

    const startTracking = () => {
      framesToTrack = JOURNEY_TRACKING_FRAMES

      if (!trackingFrame) {
        trackingFrame = requestAnimationFrame(trackProgress)
      }
    }

    const requestUpdate = () => {
      if (!frame) {
        frame = requestAnimationFrame(updateProgress)
      }

      startTracking()
    }

    updateProgress()
    scrollContainer?.addEventListener('scroll', requestUpdate, { passive: true })
    window.addEventListener('scroll', requestUpdate, { passive: true })
    window.addEventListener('resize', requestUpdate)

    return () => {
      scrollContainer?.removeEventListener('scroll', requestUpdate)
      window.removeEventListener('scroll', requestUpdate)
      window.removeEventListener('resize', requestUpdate)
      if (frame) {
        cancelAnimationFrame(frame)
      }
      if (trackingFrame) {
        cancelAnimationFrame(trackingFrame)
      }
    }
  }, [])

  return { activeStage, journeyProgress, listRef, stageRefs, visibleStages }
}

export function useLandingMotion(rootRef: RefObject<HTMLDivElement | null>) {
  useEffect(() => {
    const root = rootRef.current
    const canHover = window.matchMedia('(hover: hover) and (pointer: fine)').matches
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches

    if (!root || !canHover || reduceMotion) {
      return undefined
    }

    let frame = 0

    const handlePointerMove = (event: PointerEvent) => {
      if (frame) {
        cancelAnimationFrame(frame)
      }

      frame = requestAnimationFrame(() => {
        const x = (event.clientX / window.innerWidth - 0.5).toFixed(3)
        const y = (event.clientY / window.innerHeight - 0.5).toFixed(3)

        root.style.setProperty('--mx', x)
        root.style.setProperty('--my', y)
      })
    }

    window.addEventListener('pointermove', handlePointerMove, { passive: true })

    return () => {
      window.removeEventListener('pointermove', handlePointerMove)
      if (frame) {
        cancelAnimationFrame(frame)
      }
    }
  }, [rootRef])
}

export function useScrolledNav(rootRef: RefObject<HTMLElement | null>) {
  const [isScrolled, setIsScrolled] = useState(false)

  useEffect(() => {
    const root = rootRef.current
    const scrollContainer = root?.parentElement
    let frame = 0

    const getScrollTop = () => {
      if (scrollContainer && scrollContainer.scrollHeight > scrollContainer.clientHeight) {
        return scrollContainer.scrollTop
      }

      return window.scrollY
    }

    const updateScrolled = () => {
      frame = 0
      setIsScrolled(getScrollTop() > 36)
    }

    const requestUpdate = () => {
      if (!frame) {
        frame = requestAnimationFrame(updateScrolled)
      }
    }

    updateScrolled()
    scrollContainer?.addEventListener('scroll', requestUpdate, { passive: true })
    window.addEventListener('scroll', requestUpdate, { passive: true })

    return () => {
      scrollContainer?.removeEventListener('scroll', requestUpdate)
      window.removeEventListener('scroll', requestUpdate)
      if (frame) {
        cancelAnimationFrame(frame)
      }
    }
  }, [rootRef])

  return isScrolled
}
