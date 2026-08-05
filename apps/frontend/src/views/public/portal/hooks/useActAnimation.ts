import { useState, useEffect, useRef } from 'react'

type AnimPhase = 'hidden' | 'entering' | 'visible' | 'exiting'

export function useActAnimation(visible: boolean) {
  const [phase, setPhase] = useState('hidden' as AnimPhase)
  const prevVisible = useRef(false)
  const exitTimer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined)
  const enterFrame = useRef<ReturnType<typeof requestAnimationFrame> | undefined>(undefined)

  useEffect(() => {
    // Cleanup any pending timers/frames from previous effect run
    clearTimeout(exitTimer.current)
    if (enterFrame.current) cancelAnimationFrame(enterFrame.current)

    if (visible && !prevVisible.current) {
      // Entering
      setPhase('entering')
      enterFrame.current = requestAnimationFrame(() => {
        enterFrame.current = undefined
        setPhase('visible')
      })
    } else if (!visible && prevVisible.current) {
      // Exiting
      setPhase('exiting')
      exitTimer.current = setTimeout(() => setPhase('hidden'), 200)
    }

    prevVisible.current = visible
  }, [visible])

  const shouldRender = phase !== 'hidden'
  const animClass = phase === 'exiting' ? 'portal-animate-out' : 'portal-animate-in'
  const cardClass = phase === 'exiting' ? 'portal-animate-out--card' : 'portal-animate-in--card'
  const leftClass = phase === 'exiting' ? 'portal-animate-out--right' : 'portal-animate-in--left'

  return { phase, shouldRender, animClass, cardClass, leftClass }
}
