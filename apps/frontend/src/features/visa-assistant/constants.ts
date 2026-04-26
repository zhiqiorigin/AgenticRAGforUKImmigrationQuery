export const SAMPLE_QUESTIONS = [
  'How much does a family visa cost?',
  'I want to join my spouse from outside the UK. How much does a family visa cost?',
  'What documents do I need for a Student visa if I already have a CAS?',
  'Am I eligible for a Skilled Worker visa?',
]

export const WORKSPACE_NAV_ITEMS = [
  { id: 'overview', label: 'Overview', meta: 'case control' },
  { id: 'assistant', label: 'Assistant', meta: 'chat and citations' },
  { id: 'materials', label: 'Materials', meta: 'document planning' },
  { id: 'policy', label: 'Policy', meta: 'knowledge base' },
  { id: 'review', label: 'Review', meta: 'answer reliability' },
  { id: 'operations', label: 'Operations', meta: 'BFF traffic' },
] as const

export const MATERIAL_GROUPS = [
  {
    title: 'Identity and travel',
    progress: 75,
    items: ['Current passport', 'Previous travel history', 'BRP or immigration status if applicable'],
  },
  {
    title: 'Route evidence',
    progress: 45,
    items: ['CAS / CoS / partner evidence', 'Accommodation details', 'Relationship or sponsorship proof'],
  },
  {
    title: 'Finance',
    progress: 30,
    items: ['Bank statements', 'Fee and IHS estimate', 'Sponsor undertaking where needed'],
  },
  {
    title: 'Translations',
    progress: 15,
    items: ['Certified translations', 'Original document pairing', 'Translator declaration'],
  },
]

export const POLICY_AREAS = [
  { name: 'Family visa', namespace: 'family', documents: 18, freshness: 'Policy-linked' },
  { name: 'Student visa', namespace: 'student', documents: 14, freshness: 'Policy-linked' },
  { name: 'Skilled Worker', namespace: 'work', documents: 21, freshness: 'Policy-linked' },
  { name: 'Visitor visa', namespace: 'visit', documents: 12, freshness: 'Policy-linked' },
]

export const REVIEW_CHECKS = [
  { label: 'Policy citation coverage', status: 'Ready', score: 92 },
  { label: 'Fee claim support', status: 'Needs evidence', score: 68 },
  { label: 'Clarification handling', status: 'Ready', score: 86 },
  { label: 'Unsupported claim scan', status: 'Ready', score: 94 },
]
