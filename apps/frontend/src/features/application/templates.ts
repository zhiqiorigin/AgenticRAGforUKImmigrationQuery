import type { CaseWorkflow, CreateApplicationInput, WorkflowField, WorkflowMaterial, WorkflowStep } from './types'

const ROUTES = {
  student: { label: 'Student visa', slug: 'student-visas' },
  'skilled-worker': { label: 'Skilled Worker visa', slug: 'work-visas' },
  family: { label: 'Family visa', slug: 'family-visas' },
  unknown: { label: 'Route not confirmed', slug: 'what-you-need-to-do' },
} as const

function field(
  id: string,
  section: string,
  label: string,
  type: WorkflowField['type'],
  required: boolean,
  value = '',
  help?: string,
): WorkflowField {
  return {
    id,
    section,
    label,
    type,
    value,
    required,
    status: value ? 'confirmed' : 'missing',
    help,
    source: value ? 'user' : 'template',
    updatedAt: new Date().toISOString(),
  }
}

function baseFields(input: CreateApplicationInput): WorkflowField[] {
  const locationValue = input.location === 'inside' ? 'Inside the UK' : input.location === 'outside' ? 'Outside the UK' : ''
  const fields = [
    field('application_goal', 'Application goal', 'What do you want to achieve?', 'textarea', true, input.goal),
    field('application_location', 'Location and application', 'Where will you apply from?', 'text', true, locationValue),
    field('nationality', 'Identity and nationality', 'Nationality', 'country', true),
    field('passport_status', 'Identity and nationality', 'Do you have a valid passport?', 'boolean', true),
    field('planned_date', 'Application goal', 'Planned application date', 'date', false),
    field('dependants', 'Dependants', 'Will dependants apply with you?', 'boolean', false),
  ]

  if (input.route === 'student') {
    fields.push(
      field('has_cas', 'Study information', 'Have you received a CAS?', 'boolean', true),
      field('course', 'Study information', 'Course and education provider', 'text', true),
      field('funds', 'Funds and language', 'How will you meet the financial requirement?', 'textarea', true),
      field('english', 'Funds and language', 'How will you evidence English language ability?', 'textarea', false),
    )
  }

  if (input.route === 'skilled-worker') {
    fields.push(
      field('job_offer', 'Work information', 'Do you have a confirmed job offer?', 'boolean', true),
      field('sponsor', 'Work information', 'Licensed sponsor', 'text', true),
      field('cos', 'Work information', 'Certificate of Sponsorship status', 'text', true),
      field('salary', 'Work information', 'Salary and occupation code', 'text', true),
    )
  }

  if (input.route === 'family') {
    fields.push(
      field('relationship', 'Family information', 'Relationship to the person in the UK', 'text', true),
      field('sponsor_status', 'Family information', 'Their UK immigration status', 'text', true),
      field('relationship_evidence', 'Family information', 'How will you evidence the relationship?', 'textarea', true),
    )
  }

  return fields
}

function baseMaterials(input: CreateApplicationInput): WorkflowMaterial[] {
  const now = new Date().toISOString()
  const materials: WorkflowMaterial[] = [
    {
      id: 'passport',
      title: 'Valid passport or travel document',
      category: 'Identity',
      requirement: 'required',
      reason: 'Used to confirm identity and travel document details.',
      status: 'not_started',
      stepIds: ['prepare-materials'],
      note: '',
      source: 'template',
      citations: [],
      updatedAt: now,
    },
    {
      id: 'translations',
      title: 'Certified translations where required',
      category: 'Supporting evidence',
      requirement: 'conditional',
      reason: 'Documents not in English or Welsh may need an acceptable translation.',
      status: 'not_started',
      stepIds: ['prepare-materials'],
      note: '',
      source: 'template',
      citations: [],
      updatedAt: now,
    },
  ]

  if (input.route === 'student') {
    materials.push(
      {
        id: 'cas',
        title: 'Confirmation of Acceptance for Studies (CAS)',
        category: 'Study',
        requirement: 'required',
        reason: 'The Student visa application uses details from the CAS issued by the sponsor.',
        status: 'not_started',
        stepIds: ['confirm-route', 'prepare-materials'],
        note: '',
        source: 'template',
        citations: [],
        updatedAt: now,
      },
      {
        id: 'financial-evidence',
        title: 'Financial evidence',
        category: 'Funds',
        requirement: 'conditional',
        reason: 'Whether evidence is required depends on the applicant’s circumstances and current rules.',
        status: 'needs_review',
        stepIds: ['prepare-materials'],
        note: '',
        source: 'template',
        citations: [],
        updatedAt: now,
      },
    )
  }

  if (input.route === 'skilled-worker') {
    materials.push({
      id: 'cos-document',
      title: 'Certificate of Sponsorship details',
      category: 'Employment',
      requirement: 'required',
      reason: 'The application needs the sponsorship reference and role details.',
      status: 'not_started',
      stepIds: ['confirm-route', 'prepare-materials'],
      note: '',
      source: 'template',
      citations: [],
      updatedAt: now,
    })
  }

  if (input.route === 'family') {
    materials.push({
      id: 'relationship-document',
      title: 'Relationship evidence',
      category: 'Relationship',
      requirement: 'required',
      reason: 'Evidence should support the relationship relied on for the application.',
      status: 'not_started',
      stepIds: ['prepare-materials'],
      note: '',
      source: 'template',
      citations: [],
      updatedAt: now,
    })
  }

  return materials
}

function baseSteps(): WorkflowStep[] {
  return [
    {
      id: 'confirm-route',
      title: 'Confirm the visa route and application context',
      description: 'Check the target route, application location and facts that can change the route.',
      phase: 'Understand',
      status: 'in_progress',
      materialIds: [],
      source: 'template',
    },
    {
      id: 'complete-profile',
      title: 'Complete the application information',
      description: 'Fill confirmed template fields and identify information that is still missing.',
      phase: 'Understand',
      status: 'not_started',
      materialIds: [],
      source: 'template',
    },
    {
      id: 'prepare-materials',
      title: 'Prepare supporting materials',
      description: 'Work through required and conditional evidence and record readiness.',
      phase: 'Prepare',
      status: 'not_started',
      materialIds: ['passport', 'translations'],
      source: 'template',
    },
    {
      id: 'review-application',
      title: 'Review the application draft',
      description: 'Check confirmed answers, unresolved information and policy sources before submission.',
      phase: 'Review',
      status: 'not_started',
      materialIds: [],
      source: 'template',
    },
    {
      id: 'submit-application',
      title: 'Submit through the official application service',
      description: 'Use the official GOV.UK route when the application is ready. This product does not submit it for you.',
      phase: 'Submit',
      status: 'not_started',
      materialIds: [],
      source: 'template',
    },
  ]
}

export function createWorkflowFromTemplate(input: CreateApplicationInput): CaseWorkflow {
  const route = ROUTES[input.route]
  const now = new Date().toISOString()
  return {
    id: crypto.randomUUID(),
    title: `My ${route.label} application`,
    route: route.label,
    routeSlug: route.slug,
    goal: input.goal,
    stage: 'preparing',
    version: 1,
    templateId: `${input.route}-application-template`,
    templateVersion: 1,
    fields: baseFields(input),
    steps: baseSteps(),
    materials: baseMaterials(input),
    proposals: [],
    versions: [{ version: 1, summary: 'Application created from the route template.', source: 'created', createdAt: now }],
    activities: [
      {
        id: crypto.randomUUID(),
        label: 'Application created',
        detail: `Started from the ${route.label} template.`,
        createdAt: now,
      },
    ],
    updatedAt: now,
  }
}
