import { useRef } from 'react'
import { HeroSection } from './components/HeroSection'
import { JourneySection } from './components/JourneySection'
import { LandingNav } from './components/LandingNav'
import { ReliabilitySection } from './components/ReliabilitySection'
import { RouteSection } from './components/RouteSection'
import { WorkspaceCTA } from './components/WorkspaceCTA'
import { useActiveJourneyStage, useLandingMotion, useScrolledNav } from './hooks'
import './landing.css'

export function LandingView() {
  const { activeStage, journeyProgress, listRef, stageRefs, visibleStages } = useActiveJourneyStage()
  const pageRef = useRef<HTMLDivElement>(null)
  const isScrolled = useScrolledNav(pageRef)

  useLandingMotion(pageRef)

  return (
    <div className="lp-page" ref={pageRef}>
      <LandingNav isScrolled={isScrolled} />
      <HeroSection />
      <JourneySection activeStage={activeStage} journeyProgress={journeyProgress} listRef={listRef} stageRefs={stageRefs} visibleStages={visibleStages} />
      <RouteSection />
      <ReliabilitySection />
      <WorkspaceCTA />
    </div>
  )
}
