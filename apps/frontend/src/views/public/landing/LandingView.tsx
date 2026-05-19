import { useRef } from 'react'
import { HeroSection } from './components/HeroSection'
import { JourneySection } from './components/JourneySection'
import { LandingOverview } from './components/LandingOverview'
import { WorkspaceCTA } from './components/WorkspaceCTA'
import { useActiveJourneyStage, useLandingMotion } from './hooks'
import './landing.css'

export function LandingView() {
  const { activeStage, journeyProgress, listRef, stageRefs, visibleStages } = useActiveJourneyStage()
  const pageRef = useRef<HTMLDivElement>(null)

  useLandingMotion(pageRef)

  return (
    <div className="lp-page" ref={pageRef}>
      <HeroSection />
      <LandingOverview />
      <JourneySection activeStage={activeStage} journeyProgress={journeyProgress} listRef={listRef} stageRefs={stageRefs} visibleStages={visibleStages} />
      <WorkspaceCTA />
    </div>
  )
}
