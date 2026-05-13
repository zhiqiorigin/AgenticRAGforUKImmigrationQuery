export type JourneyStageId = 'facts' | 'policy' | 'evidence' | 'review' | 'workspace'

export type JourneyStage = {
  id: JourneyStageId
  step: string
  eyebrow: string
  title: string
  body: string
  bullets: string[]
}

export type RouteTile = {
  name: string
  detail: string
  meta: string
}

export type ReviewCheck = {
  label: string
  value: string
  tone: 'source' | 'sky' | 'navy'
}
