import { type CSSProperties, useMemo } from 'react'
import type { JourneyStageId } from '../landing.types'

export function ParticleFlow({ activeStage }: { activeStage: JourneyStageId }) {
  const particles = useMemo(() => Array.from({ length: 46 }, (_, index) => index), [])

  return (
    <div className={`lp-particle-flow is-${activeStage}`} aria-hidden="true">
      {particles.map((particle) => (
        <span key={particle} style={{ '--i': particle } as CSSProperties} />
      ))}
    </div>
  )
}
