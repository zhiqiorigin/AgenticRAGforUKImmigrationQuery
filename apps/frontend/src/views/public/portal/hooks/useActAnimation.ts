import { useState, useEffect, useRef } from 'react'

type AnimPhase = 'hidden' | 'entering' | 'visible' | 'exiting'

export function useActAnimation(visible: boolean) {
  const [phase, setPhase] = useState('hidden' as AnimPhase)
  const prevVisible = useRef(false)
  const exitTimer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined)
  const enterFrame = useRef<ReturnType<typeof requestAnimationFrame> | undefined>(undefined)

  useEffect(() => {
    // Animation phase management — setPhase calls here orchestrate visual
    // state transitions and are the purpose of this effect.
    /* eslint-disable react-hooks/set-state-in-effect */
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
    /* eslint-enable react-hooks/set-state-in-effect */
  }, [visible])

  const shouldRender = phase !== 'hidden'
  const animClass = phase === 'exiting' ? 'portal-animate-out' : 'portal-animate-in'
  const cardClass = phase === 'exiting' ? 'portal-animate-out--card' : 'portal-animate-in--card'
  const leftClass = phase === 'exiting' ? 'portal-animate-out--right' : 'portal-animate-in--left'

  return { phase, shouldRender, animClass, cardClass, leftClass }
}
