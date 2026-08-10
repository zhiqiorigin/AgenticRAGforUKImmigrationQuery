import type { CaseWorkflow, CreateApplicationInput, WorkflowField, WorkflowMaterial, WorkflowStep } from './types'
import { APPLICATION_TEMPLATE_IDENTITIES } from '@ukimmigrationcompass/application-domain'

const ROUTES = {
  student: { label: 'Student visa', slug: 'student-visas' },
  'skilled-worker': { label: 'Skilled Worker visa', slug: 'work-visas' },
  family: { label: 'Family visa', slug: 'family-visas' },
  visitor: { label: 'Standard Visitor visa', slug: 'visit-visas' },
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
    field('email', 'Identity and nationality', 'Email address', 'text', true),
    field('planned_date', 'Application goal', 'Planned application date', 'date', false),
    field('dependants', 'Dependants', 'How many dependants will apply with you?', 'text', input.route === 'student'),
    field('needs_translation', 'Supporting evidence', 'Do any documents need a certified translation?', 'boolean', false),
    field('needs_tb_test', 'Supporting evidence', 'Do you need to provide a tuberculosis test result?', 'boolean', false),
  ]

  if (input.route === 'student') {
    fields.push(
      field('has_cas', 'Study information', 'Have you received a CAS?', 'boolean', true),
      field('cas_reference', 'Study information', 'CAS reference number', 'text', true),
      field('course', 'Study information', 'Course and education provider', 'text', true),
      field('course_level', 'Study information', 'Course level', 'text', true),
      field('academic_evidence_requirement', 'Study information', 'Are academic admission documents required?', 'text', true),
      field('english_evidence_method', 'Study information', 'How will you meet the English language requirement?', 'text', true),
      field('needs_atas', 'Study information', 'Does your CAS or sponsor confirm that ATAS is required?', 'boolean', true),
      field('current_uk_permission_12_months', 'Application context', 'Have you lived in the UK with valid permission for at least 12 months?', 'boolean', false),
      field('financial_evidence_requirement', 'Funds', 'What financial evidence position applies?', 'text', true),
      field('study_location', 'Funds', 'Will you study in London or outside London?', 'text', false),
      field('funds_source', 'Funds', 'Primary source of funds', 'text', false),
      field('funds', 'Funds', 'Financial calculation and holding period', 'textarea', false),
      field('under_18', 'Supporting evidence', 'Will you be under 18 when you apply?', 'boolean', true),
      field('recent_financial_sponsorship', 'Supporting evidence', 'In the last 12 months, did a government or international scholarship agency sponsor both course fees and living costs?', 'boolean', true),
      field('dependant_eligibility_basis', 'Dependants', 'Basis on which accompanying dependants are eligible', 'textarea', false),
    )
  }

  if (input.route === 'skilled-worker') {
    fields.push(
      field('job_offer', 'Work information', 'Do you have a confirmed job offer?', 'boolean', true),
      field('sponsor', 'Work information', 'Licensed sponsor', 'text', true),
      field('cos', 'Work information', 'Certificate of Sponsorship status', 'text', true),
      field('salary', 'Work information', 'Annual salary', 'text', true),
      field('occupation_code', 'Work information', 'Occupation code', 'text', true),
      field('english', 'Work information', 'How will you evidence English language ability?', 'textarea', true),
      field('needs_maintenance_evidence', 'Supporting evidence', 'Do you need to provide maintenance funds evidence?', 'boolean', false),
      field('needs_criminal_record', 'Supporting evidence', 'Does your role require a criminal record certificate?', 'boolean', false),
      field('needs_atas', 'Supporting evidence', 'Has your employer told you that you need ATAS?', 'boolean', false),
    )
  }

  if (input.route === 'family') {
    fields.push(
      field('family_route', 'Family information', 'Who are you applying to join or stay with?', 'text', true),
      field('relationship', 'Family information', 'Relationship to the person in the UK', 'text', true),
      field('sponsor_status', 'Family information', 'Their UK immigration status', 'text', true),
      field('relationship_evidence', 'Family information', 'How will you evidence the relationship?', 'textarea', true),
      field('english', 'Family information', 'How will you evidence English language ability?', 'textarea', false),
      field('funds', 'Family information', 'How will you meet the financial requirement?', 'textarea', false),
      field('financial_evidence_required', 'Supporting evidence', 'Do you need to provide financial evidence for this application?', 'boolean', false),
    )
  }

  if (input.route === 'visitor') {
    fields.push(
      field('visa_requirement', 'Visit information', 'What permission do you need to visit the UK?', 'text', true),
      field('visit_purpose', 'Visit information', 'What is the main purpose of your visit?', 'text', true),
      field('arrival_date', 'Visit information', 'Planned arrival date', 'date', true),
      field('departure_date', 'Visit information', 'Planned departure date', 'date', true),
      field('places_to_visit', 'Visit information', 'Where do you plan to visit?', 'textarea', true),
      field('accommodation', 'Visit information', 'Where will you stay?', 'textarea', true),
      field('estimated_trip_cost', 'Visit information', 'Estimated total trip cost', 'text', true),
      field('travelling_companions', 'Visit information', 'Who will travel with you?', 'textarea', false),
      field('employment_status', 'Personal circumstances', 'Current employment or study status', 'text', true),
      field('annual_income', 'Personal circumstances', 'Annual income, if any', 'text', false),
      field('home_address_duration', 'Personal circumstances', 'Current home address and how long you have lived there', 'textarea', true),
      field('home_country_ties', 'Personal circumstances', 'Why will you return after the visit?', 'textarea', true),
      field('travel_history', 'Travel history', 'Travel history during the past 10 years', 'textarea', false),
      field('previous_uk_issues', 'Travel history', 'Previous UK visa refusals or entry issues', 'textarea', true),
      field('offences', 'Travel history', 'Criminal, civil or immigration offences', 'textarea', true),
      field('funding_source', 'Funds', 'Who will pay for the trip?', 'text', true),
      field('available_funds', 'Funds', 'Funds available for this trip', 'textarea', true),
      field('sponsor_details', 'Funds', 'Sponsor details and support provided', 'textarea', false),
      field('uk_contact', 'Visit information', 'Family, friends or hosts in the UK', 'textarea', false),
      field('under_18', 'Supporting evidence', 'Will the applicant be under 18?', 'boolean', true),
      field('minor_travel_arrangement', 'Supporting evidence', 'Travel, consent and accommodation arrangements for the child', 'textarea', false),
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

  if (input.route !== 'visitor') {
    materials.push({
      id: 'tb-test',
      title: 'Tuberculosis test result',
      category: 'Supporting evidence',
      requirement: 'conditional',
      reason: 'This may be required depending on where the applicant has lived and the application route.',
      status: 'not_started',
      stepIds: ['prepare-materials'],
      note: '',
      source: 'template',
      citations: [],
      updatedAt: now,
    })
  }

  if (input.route === 'student') {
    materials.push(
      {
        id: 'cas',
        title: 'CAS statement copy',
        category: 'Study',
        requirement: 'conditional',
        reason: 'Keep a copy to check the course and sponsor details. The required application item is the CAS reference number.',
        status: 'not_started',
        stepIds: ['complete-profile'],
        note: '',
        source: 'template',
        citations: [],
        updatedAt: now,
      },
      {
        id: 'academic-evidence',
        title: 'Qualifications and evidence used to obtain the CAS',
        category: 'Study',
        requirement: 'conditional',
        reason: 'Certificates, transcripts, online results or references may be required depending on the CAS and evidence provisions.',
        status: 'not_started',
        stepIds: ['complete-profile'],
        note: '',
        source: 'template',
        citations: [],
        updatedAt: now,
      },
      {
        id: 'english-evidence',
        title: 'English language evidence',
        category: 'Study',
        requirement: 'conditional',
        reason: 'The evidence depends on whether English is met through sponsor assessment, a SELT, a UK qualification, an overseas degree or an exemption.',
        status: 'not_started',
        stepIds: ['complete-profile'],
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
      {
        id: 'atas',
        title: 'Academic Technology Approval Scheme certificate',
        category: 'Study',
        requirement: 'conditional',
        reason: 'Some courses and applicants require a valid ATAS certificate.',
        status: 'not_started',
        stepIds: ['prepare-materials'],
        note: '',
        source: 'template',
        citations: [],
        updatedAt: now,
      },
      {
        id: 'parental-consent',
        title: 'Parental or legal guardian consent and relationship evidence',
        category: 'Study',
        requirement: 'conditional',
        reason: 'Applicants under 18 may need consent and evidence of their relationship to a parent or guardian.',
        status: 'not_started',
        stepIds: ['prepare-materials'],
        note: '',
        source: 'template',
        citations: [],
        updatedAt: now,
      },
      {
        id: 'financial-sponsor-consent',
        title: 'Financial sponsor consent',
        category: 'Funds',
        requirement: 'conditional',
        reason: 'Written consent may be required after recent financial sponsorship.',
        status: 'not_started',
        stepIds: ['prepare-materials'],
        note: '',
        source: 'template',
        citations: [],
        updatedAt: now,
      },
      {
        id: 'dependant-evidence',
        title: 'Dependant identity and relationship evidence',
        category: 'Dependants',
        requirement: 'conditional',
        reason: 'Each eligible dependant applies separately and needs their own identity, relationship and financial evidence.',
        status: 'not_started',
        stepIds: ['prepare-materials'],
        note: '',
        source: 'template',
        citations: [],
        updatedAt: now,
      },
    )
  }

  if (input.route === 'skilled-worker') {
    materials.push(
      {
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
      },
      {
        id: 'english-evidence',
        title: 'English language evidence',
        category: 'Employment',
        requirement: 'required',
        reason: 'The application needs evidence of English knowledge.',
        status: 'not_started',
        stepIds: ['prepare-materials'],
        note: '',
        source: 'template',
        citations: [],
        updatedAt: now,
      },
      {
        id: 'maintenance-evidence',
        title: 'Maintenance funds evidence',
        category: 'Funds',
        requirement: 'conditional',
        reason: 'Personal savings evidence may be needed unless the sponsorship confirms support.',
        status: 'not_started',
        stepIds: ['prepare-materials'],
        note: '',
        source: 'template',
        citations: [],
        updatedAt: now,
      },
      {
        id: 'criminal-record',
        title: 'Criminal record certificate',
        category: 'Employment',
        requirement: 'conditional',
        reason: 'Applicants in certain roles may need a criminal record certificate.',
        status: 'not_started',
        stepIds: ['prepare-materials'],
        note: '',
        source: 'template',
        citations: [],
        updatedAt: now,
      },
      {
        id: 'atas',
        title: 'Academic Technology Approval Scheme certificate',
        category: 'Employment',
        requirement: 'conditional',
        reason: 'Some sensitive research roles at PhD level or above may require ATAS.',
        status: 'not_started',
        stepIds: ['prepare-materials'],
        note: '',
        source: 'template',
        citations: [],
        updatedAt: now,
      },
    )
  }

  if (input.route === 'family') {
    materials.push(
      {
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
      },
      {
        id: 'financial-evidence',
        title: 'Financial evidence',
        category: 'Funds',
        requirement: 'conditional',
        reason: 'The evidence depends on the family route and financial basis relied on.',
        status: 'not_started',
        stepIds: ['prepare-materials'],
        note: '',
        source: 'template',
        citations: [],
        updatedAt: now,
      },
      {
        id: 'english-evidence',
        title: 'English language evidence',
        category: 'Relationship',
        requirement: 'conditional',
        reason: 'Some family visa applications require proof of English knowledge.',
        status: 'not_started',
        stepIds: ['prepare-materials'],
        note: '',
        source: 'template',
        citations: [],
        updatedAt: now,
      },
    )
  }

  if (input.route === 'visitor') {
    materials.push(
      {
        id: 'trip-plan',
        title: 'Travel plan and accommodation details',
        category: 'Visit',
        requirement: 'conditional',
        reason: 'The itinerary should explain the permitted activities, dates, places and accommodation without relying on unnecessary non-refundable bookings.',
        status: 'not_started',
        stepIds: ['complete-profile'],
        note: '',
        source: 'template',
        citations: [],
        updatedAt: now,
      },
      {
        id: 'personal-circumstances-evidence',
        title: 'Evidence of personal circumstances and reasons to return',
        category: 'Personal circumstances',
        requirement: 'conditional',
        reason: 'Employment, study, residence, family or other evidence can support that the applicant is a genuine visitor who will leave the UK.',
        status: 'not_started',
        stepIds: ['prepare-materials'],
        note: '',
        source: 'template',
        citations: [],
        updatedAt: now,
      },
      {
        id: 'visitor-financial-evidence',
        title: 'Evidence of funds and income',
        category: 'Funds',
        requirement: 'conditional',
        reason: 'Evidence should show access to enough funds for the stated trip and explain the source of significant deposits.',
        status: 'not_started',
        stepIds: ['prepare-materials'],
        note: '',
        source: 'template',
        citations: [],
        updatedAt: now,
      },
      {
        id: 'visitor-sponsor-evidence',
        title: 'Sponsor support and financial evidence',
        category: 'Funds',
        requirement: 'conditional',
        reason: 'If another person pays, show the support offered, relationship, available funds and their UK status where relevant.',
        status: 'not_started',
        stepIds: ['prepare-materials'],
        note: '',
        source: 'template',
        citations: [],
        updatedAt: now,
      },
      {
        id: 'minor-consent',
        title: 'Parental consent and child travel arrangements',
        category: 'Supporting evidence',
        requirement: 'conditional',
        reason: 'Applicants under 18 need suitable travel and accommodation arrangements and may need written parental consent.',
        status: 'not_started',
        stepIds: ['prepare-materials'],
        note: '',
        source: 'template',
        citations: [],
        updatedAt: now,
      },
    )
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
  const templateIdentity = APPLICATION_TEMPLATE_IDENTITIES[input.route]
  return {
    id: crypto.randomUUID(),
    title: `My ${route.label} application`,
    route: route.label,
    routeSlug: route.slug,
    goal: input.goal,
    stage: 'preparing',
    version: 1,
    applicationRevision: 1,
    applicationVersion: 1,
    templateId: templateIdentity.id,
    templateVersion: templateIdentity.version,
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
