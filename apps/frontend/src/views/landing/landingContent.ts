import type { JourneyStage, ReviewCheck, RouteTile } from './landing.types'

export const ROUTES: RouteTile[] = [
  { name: 'Student', detail: 'CAS, funds, dependants', meta: 'Study route evidence' },
  { name: 'Skilled Worker', detail: 'CoS, salary, sponsor', meta: 'Sponsor-led checks' },
  { name: 'Family', detail: 'income, relationship, housing', meta: 'Relationship evidence' },
  { name: 'Visitor', detail: 'purpose, duration, evidence', meta: 'Travel intent file' },
]

export const JOURNEY_STAGES: JourneyStage[] = [
  {
    id: 'facts',
    step: '01',
    eyebrow: 'Understand the route',
    title: 'Turn a visa question into case facts.',
    body: 'Capture the route, timeline, location, dependants, funds, travel history, and missing information before the assistant answers.',
    bullets: ['Route context', 'Missing facts', 'Deadline awareness'],
  },
  {
    id: 'policy',
    step: '02',
    eyebrow: 'Ask policy questions',
    title: 'Answer with policy sources attached.',
    body: 'Responses stay grounded in GOV.UK references, with assumptions separated from cited claims and facts that still need confirmation.',
    bullets: ['Source tracking', 'Citation markers', 'Assumption checks'],
  },
  {
    id: 'evidence',
    step: '03',
    eyebrow: 'Build the evidence list',
    title: 'Translate requirements into materials.',
    body: 'The workspace turns requirements into a checklist that marks what is ready, missing, or needs review.',
    bullets: ['Document groups', 'Readiness status', 'Next action'],
  },
  {
    id: 'review',
    step: '04',
    eyebrow: 'Check reliability',
    title: 'Review the answer before relying on it.',
    body: 'Coverage, unsupported claims, freshness, and missing facts are checked so users know where the answer is strong and where it needs care.',
    bullets: ['Citation coverage', 'Unsupported claims', 'Freshness review'],
  },
  {
    id: 'workspace',
    step: '05',
    eyebrow: 'Enter the workspace',
    title: 'Move from guidance into a working file.',
    body: 'Overview, Assistant, Materials, Policy Library, and Review stay connected around the same case context.',
    bullets: ['Case overview', 'Assistant thread', 'Evidence workspace'],
  },
]

export const TRUST_SIGNALS = ['GOV.UK source tracking', 'Bilingual explanation', 'Unsupported claim checks']

export const REVIEW_CHECKS: ReviewCheck[] = [
  { label: 'Citation coverage', value: '92%', tone: 'source' },
  { label: 'Missing facts', value: '3', tone: 'sky' },
  { label: 'Unsupported claims', value: '0', tone: 'navy' },
]
