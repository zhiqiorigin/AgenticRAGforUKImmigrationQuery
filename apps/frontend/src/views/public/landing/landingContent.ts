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
    eyebrow: 'Consultation',
    title: '初步咨询与资格评估',
    body: '了解您的背景与目标，评估签证资格与可行性，为您明确方向与下一步行动建议。',
    bullets: ['资格评估', '基础评估', '目标匹配'],
  },
  {
    id: 'policy',
    step: '02',
    eyebrow: 'Route planning',
    title: '路线规划与风险识别',
    body: '结合最新政策与案例，定制个性化申请路径，识别潜在风险并制定应对策略。',
    bullets: ['方案定制', '风险识别', '政策校验'],
  },
  {
    id: 'evidence',
    step: '03',
    eyebrow: 'Documents',
    title: '材料清单与文书准备',
    body: '提供精准材料清单，协助准备并审核文书，确保材料真实、完整、符合要求。',
    bullets: ['材料清单', '文书撰写', '材料核对'],
  },
  {
    id: 'review',
    step: '04',
    eyebrow: 'Submission',
    title: '递交申请与进度跟踪',
    body: '完成在线递交与预约，实时跟踪申请进度，及时提醒关键节点与补充材料。',
    bullets: ['申请递交', '进度提醒', '沟通支持'],
  },
  {
    id: 'workspace',
    step: '05',
    eyebrow: 'Aftercare',
    title: '结果支持与后续建议',
    body: '协助解读结果并提供后续建议，为登陆、转签或续签申请提供持续支持。',
    bullets: ['结果解读', '后续规划', '持续支持'],
  },
]

export const TRUST_SIGNALS = ['GOV.UK source tracking', 'Bilingual explanation', 'Unsupported claim checks']

export const REVIEW_CHECKS: ReviewCheck[] = [
  { label: 'Citation coverage', value: '92%', tone: 'source' },
  { label: 'Missing facts', value: '3', tone: 'sky' },
  { label: 'Unsupported claims', value: '0', tone: 'navy' },
]
