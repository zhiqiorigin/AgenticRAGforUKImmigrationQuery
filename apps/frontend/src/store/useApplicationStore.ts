import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { createVisaCase, deleteVisaCase, getVisaCase, listVisaCases, updateVisaCase } from '../api/endpoints/cases.api'
import type { ApiError } from '../api/axiosClient'
import { createWorkflowFromTemplate } from '../features/application/templates'
import type {
  CaseWorkflow,
  CreateApplicationInput,
  WorkflowChangeDecision,
  WorkflowMaterial,
  WorkflowMaterialStatus,
  WorkflowProposal,
  WorkflowStep,
  WorkflowStepStatus,
} from '../features/application/types'
import type { Citation } from '../types/api'
import type { VisaCase, VisaCaseInput } from '../types/api'

export type ApplicationSyncStatus = 'idle' | 'syncing' | 'synced' | 'error'

type ApplicationState = {
  application?: CaseWorkflow
  applications: VisaCase[]
  workflowCache: Record<string, CaseWorkflow>
  isApplicationsLoading: boolean
  applicationsError: string | null
  syncStatus: ApplicationSyncStatus
  syncError: string | null
  createApplication: (input: CreateApplicationInput) => Promise<void>
  initializeApplication: () => Promise<void>
  loadApplications: () => Promise<void>
  switchApplication: (caseId: string) => Promise<void>
  startNewApplication: () => void
  deleteApplication: (caseId: string) => Promise<void>
  synchronizeApplication: () => Promise<void>
  renameApplication: (title: string) => void
  updateField: (fieldId: string, value: string) => void
  updateStepStatus: (stepId: string, status: WorkflowStepStatus, blockedReason?: string) => void
  addStep: (step: Omit<WorkflowStep, 'id' | 'source' | 'materialIds'>) => void
  updateMaterialStatus: (materialId: string, status: WorkflowMaterialStatus) => void
  updateMaterialNote: (materialId: string, note: string) => void
  recordMaterialFile: (materialId: string, fileName: string) => void
  clearMaterialFiles: (materialId: string) => void
  addMaterial: (material: Omit<WorkflowMaterial, 'id' | 'source' | 'updatedAt' | 'citations'>) => void
  proposeAssistantFacts: (input: {
    sourceConversationId?: string
    sourceMessageId: string
    facts: Record<string, unknown>
    citations: Citation[]
  }) => void
  decideProposalChange: (proposalId: string, changeId: string, decision: WorkflowChangeDecision, editedValue?: string) => void
  applyProposal: (proposalId: string) => void
  rejectProposal: (proposalId: string) => void
}

let caseMutationQueue: Promise<void> = Promise.resolve()
let applicationSyncTimer: ReturnType<typeof setTimeout> | undefined
let pendingApplicationSync: CaseWorkflow | undefined

function enqueueCaseMutation(task: () => Promise<void>) {
  const result = caseMutationQueue.then(task, task)
  caseMutationQueue = result.catch(() => undefined)
  return result
}

function scheduleApplicationSync(get: () => ApplicationState) {
  pendingApplicationSync = get().application
  if (applicationSyncTimer) clearTimeout(applicationSyncTimer)
  applicationSyncTimer = setTimeout(() => {
    const snapshot = pendingApplicationSync
    applicationSyncTimer = undefined
    pendingApplicationSync = undefined
    if (!snapshot) return
    if (get().application?.id === snapshot.id) {
      void get().synchronizeApplication()
      return
    }
    void enqueueCaseMutation(async () => {
      try {
        await updateVisaCase(snapshot.id, toVisaCaseInput(snapshot))
      } catch (error) {
        useApplicationStore.setState({
          applicationsError: syncErrorMessage(error),
        })
      }
    })
  }, 500)
}

const FACT_LABELS: Record<string, string> = {
  has_cas: 'CAS status',
  application_location: 'Application location',
  location: 'Application location',
  dependants: 'Dependants',
  nationality: 'Nationality',
  job_offer: 'Job offer',
  sponsor: 'Licensed sponsor',
  relationship: 'Relationship',
}

function displayValue(value: unknown) {
  if (typeof value === 'boolean') return value ? 'Yes' : 'No'
  if (Array.isArray(value)) return value.join(', ')
  if (value === null || value === undefined) return ''
  return String(value)
}

function resolveFieldId(key: string) {
  if (key === 'location') return 'application_location'
  return key
}

function getFieldValue(application: CaseWorkflow, fieldId: string) {
  return application.fields.find((field) => field.id === fieldId)?.value.trim() || undefined
}

function parseDependants(value?: string) {
  if (!value || !/^\d+$/.test(value)) return undefined
  const count = Number(value)
  return count >= 0 && count <= 20 ? count : undefined
}

function toVisaCaseInput(application: CaseWorkflow): VisaCaseInput {
  const knownFacts = application.fields.reduce<Record<string, unknown>>((facts, field) => {
    if (field.status === 'confirmed' && field.value.trim()) {
      facts[field.id] = field.value.trim()
    }
    return facts
  }, {})
  const nationality = getFieldValue(application, 'nationality')
  const location = getFieldValue(application, 'application_location')
  const dependants = parseDependants(getFieldValue(application, 'dependants'))

  return {
    title: application.title,
    route: application.route,
    stage: application.stage,
    ...(nationality ? { nationality } : {}),
    ...(location ? { location } : {}),
    ...(dependants !== undefined ? { dependants } : {}),
    knownFacts,
    workflow: application as unknown as Record<string, unknown>,
  }
}

function toRouteInput(route?: string): CreateApplicationInput['route'] {
  const normalized = route?.toLowerCase() ?? ''
  if (normalized.includes('student')) return 'student'
  if (normalized.includes('skilled')) return 'skilled-worker'
  if (normalized.includes('family')) return 'family'
  if (normalized.includes('visitor') || normalized.includes('visit visa')) return 'visitor'
  return 'unknown'
}

function toLocationInput(location?: string): CreateApplicationInput['location'] {
  const normalized = location?.toLowerCase() ?? ''
  if (normalized.includes('inside')) return 'inside'
  if (normalized.includes('outside')) return 'outside'
  return 'unknown'
}

function isApplicationStage(value?: string): value is CaseWorkflow['stage'] {
  return value === 'exploring' || value === 'preparing' || value === 'needs_review' || value === 'ready' || value === 'submitted'
}

function reconcileApplicationTemplate(application: CaseWorkflow): CaseWorkflow {
  const currentTemplate = createWorkflowFromTemplate({
    route: toRouteInput(application.route),
    location: toLocationInput(getFieldValue(application, 'application_location')),
    goal: application.goal,
  })
  const templateFieldIds = new Set(currentTemplate.fields.map((field) => field.id))
  const templateStepIds = new Set(currentTemplate.steps.map((step) => step.id))
  const templateMaterialIds = new Set(currentTemplate.materials.map((material) => material.id))

  return {
    ...application,
    templateId: currentTemplate.templateId,
    templateVersion: currentTemplate.templateVersion,
    fields: [
      ...currentTemplate.fields.map((field) => {
        const existing = application.fields.find((item) => item.id === field.id)
        return existing
          ? {
              ...field,
              value: existing.value,
              status: existing.status,
              source: existing.source,
              updatedAt: existing.updatedAt,
            }
          : field
      }),
      ...application.fields.filter((field) => !templateFieldIds.has(field.id)),
    ],
    steps: [
      ...currentTemplate.steps.map((step) => application.steps.find((item) => item.id === step.id) ?? step),
      ...application.steps.filter((step) => !templateStepIds.has(step.id)),
    ],
    materials: [
      ...currentTemplate.materials.map((material) => {
        const existing = application.materials.find((item) => item.id === material.id)
        return existing
          ? {
              ...material,
              status: existing.status,
              note: existing.note,
              source: existing.source,
              citations: existing.citations,
              updatedAt: existing.updatedAt,
            }
          : material
      }),
      ...application.materials.filter((material) => !templateMaterialIds.has(material.id)),
    ],
  }
}

function workflowFromVisaCase(visaCase: VisaCase): CaseWorkflow {
  if (
    visaCase.workflow
    && visaCase.workflow.id === visaCase.id
    && Array.isArray(visaCase.workflow.fields)
    && Array.isArray(visaCase.workflow.steps)
    && Array.isArray(visaCase.workflow.materials)
  ) {
    return reconcileApplicationTemplate(visaCase.workflow as unknown as CaseWorkflow)
  }
  const goal = displayValue(visaCase.knownFacts.application_goal) || 'Prepare a UK visa application'
  const workflow = createWorkflowFromTemplate({
    route: toRouteInput(visaCase.route),
    location: toLocationInput(visaCase.location),
    goal,
  })
  const now = new Date().toISOString()

  return {
    ...workflow,
    id: visaCase.id,
    title: visaCase.title,
    stage: isApplicationStage(visaCase.stage) ? visaCase.stage : workflow.stage,
    fields: workflow.fields.map((field) => {
      const rawValue = visaCase.knownFacts[field.id]
        ?? (field.id === 'application_location' ? visaCase.knownFacts.location ?? visaCase.location : undefined)
        ?? (field.id === 'nationality' ? visaCase.nationality : undefined)
      const value = displayValue(rawValue)
      if (!value) return field
      return {
        ...field,
        value,
        status: 'uncertain',
        source: 'conversation',
        updatedAt: visaCase.updatedAt,
      }
    }),
    activities: [
      {
        id: crypto.randomUUID(),
        label: 'Application restored',
        detail: 'Recovered the compact case context from the development BFF.',
        createdAt: now,
      },
      ...workflow.activities,
    ],
    updatedAt: visaCase.updatedAt,
  }
}

function syncErrorMessage(error: unknown) {
  return (error as ApiError)?.message || 'The application could not be synchronized with the development server.'
}

function nextVersion(application: CaseWorkflow, summary: string, source: 'user_edit' | 'ai_proposal') {
  const now = new Date().toISOString()
  const version = application.version + 1
  return {
    ...application,
    version,
    updatedAt: now,
    versions: [{ version, summary, source, createdAt: now }, ...application.versions],
    activities: [
      { id: crypto.randomUUID(), label: source === 'ai_proposal' ? 'AI changes confirmed' : 'Application updated', detail: summary, createdAt: now },
      ...application.activities,
    ],
  }
}

export const useApplicationStore = create<ApplicationState>()(
  persist(
    (set, get) => ({
      application: undefined,
      applications: [],
      workflowCache: {},
      isApplicationsLoading: false,
      applicationsError: null,
      syncStatus: 'idle',
      syncError: null,
      createApplication: (input) => enqueueCaseMutation(async () => {
        set({ syncStatus: 'syncing', syncError: null })
        const draft = createWorkflowFromTemplate(input)
        try {
          const visaCase = await createVisaCase(toVisaCaseInput(draft))
          const application = workflowFromVisaCase(visaCase)
          set((state) => ({
            application,
            applications: [
              visaCase,
              ...state.applications.filter((item) => item.id !== visaCase.id),
            ],
            workflowCache: {
              ...state.workflowCache,
              [visaCase.id]: application,
            },
            syncStatus: 'synced',
            syncError: null,
          }))
        } catch (error) {
          set({ syncStatus: 'error', syncError: syncErrorMessage(error) })
        }
      }),
      initializeApplication: () => enqueueCaseMutation(async () => {
        set({ syncStatus: 'syncing', syncError: null })
        const current = get().application
        try {
          if (!current) {
            const response = await listVisaCases({ status: 'active', limit: 20, offset: 0 })
            const visaCase = response.items[0]
            const cached = visaCase ? get().workflowCache[visaCase.id] : undefined
            set({
              application: cached ?? (visaCase ? workflowFromVisaCase(visaCase) : undefined),
              applications: response.items,
              syncStatus: 'synced',
              syncError: null,
            })
            return
          }

          let visaCase: VisaCase
          try {
            visaCase = await getVisaCase(current.id)
            if (!visaCase.workflow) {
              visaCase = await updateVisaCase(current.id, toVisaCaseInput(current))
            }
          } catch (error) {
            if ((error as ApiError)?.status !== 404) throw error
            const response = await listVisaCases({ status: 'active', limit: 20, offset: 0 })
            const matching = response.items.find((item) => item.title === current.title && item.route === current.route)
              ?? response.items[0]
            visaCase = matching
              ? await updateVisaCase(matching.id, toVisaCaseInput(current))
              : await createVisaCase(toVisaCaseInput(current))
          }

          set({
            application: workflowFromVisaCase(visaCase),
            applications: [
              visaCase,
              ...get().applications.filter((item) => item.id !== visaCase.id),
            ],
            syncStatus: 'synced',
            syncError: null,
          })
        } catch (error) {
          set({ syncStatus: 'error', syncError: syncErrorMessage(error) })
        }
      }),
      loadApplications: () => enqueueCaseMutation(async () => {
        set({ isApplicationsLoading: true, applicationsError: null })
        try {
          const response = await listVisaCases({ status: 'active', limit: 100, offset: 0 })
          set({
            applications: response.items,
            isApplicationsLoading: false,
            applicationsError: null,
          })
        } catch (error) {
          set({
            isApplicationsLoading: false,
            applicationsError: syncErrorMessage(error),
          })
        }
      }),
      switchApplication: (caseId) => enqueueCaseMutation(async () => {
        const state = get()
        if (state.application?.id === caseId) return

        set({ isApplicationsLoading: true, applicationsError: null })
        try {
          const visaCase = state.applications.find((item) => item.id === caseId)
            ?? await getVisaCase(caseId)
          const target = workflowFromVisaCase(visaCase)
          const current = state.application

          set((latest) => ({
            application: target,
            applications: [
              visaCase,
              ...latest.applications.filter((item) => item.id !== visaCase.id),
            ],
            workflowCache: {
              ...latest.workflowCache,
              ...(current ? { [current.id]: current } : {}),
              [target.id]: target,
            },
            isApplicationsLoading: false,
            applicationsError: null,
            syncStatus: 'synced',
            syncError: null,
          }))
        } catch (error) {
          set({
            isApplicationsLoading: false,
            applicationsError: syncErrorMessage(error),
          })
        }
      }),
      startNewApplication: () =>
        set((state) => ({
          application: undefined,
          workflowCache: {
            ...state.workflowCache,
            ...(state.application ? { [state.application.id]: state.application } : {}),
          },
          syncStatus: 'idle',
          syncError: null,
        })),
      deleteApplication: (caseId) => enqueueCaseMutation(async () => {
        set({ isApplicationsLoading: true, applicationsError: null })
        try {
          await deleteVisaCase(caseId)
          const state = get()
          const remaining = state.applications.filter((item) => item.id !== caseId)
          const nextCase = state.application?.id === caseId ? remaining[0] : undefined
          const nextApplication = nextCase
            ? state.workflowCache[nextCase.id] ?? workflowFromVisaCase(nextCase)
            : state.application?.id === caseId
              ? undefined
              : state.application
          const remainingCache = { ...state.workflowCache }
          delete remainingCache[caseId]

          set({
            application: nextApplication,
            applications: remaining,
            workflowCache: remainingCache,
            isApplicationsLoading: false,
            applicationsError: null,
            syncStatus: 'synced',
            syncError: null,
          })
        } catch (error) {
          set({
            isApplicationsLoading: false,
            applicationsError: syncErrorMessage(error),
          })
        }
      }),
      synchronizeApplication: () => enqueueCaseMutation(async () => {
        const application = get().application
        if (!application) return
        set({ syncStatus: 'syncing', syncError: null })
        try {
          const visaCase = await updateVisaCase(application.id, toVisaCaseInput(application))
          set((state) => ({
            application: state.application ? { ...state.application, id: visaCase.id } : undefined,
            syncStatus: 'synced',
            syncError: null,
          }))
        } catch (error) {
          if ((error as ApiError)?.status === 404) {
            try {
              const visaCase = await createVisaCase(toVisaCaseInput(application))
              set((state) => ({
                application: state.application ? { ...state.application, id: visaCase.id } : undefined,
                syncStatus: 'synced',
                syncError: null,
              }))
              return
            } catch (recreateError) {
              set({ syncStatus: 'error', syncError: syncErrorMessage(recreateError) })
              return
            }
          }
          set({ syncStatus: 'error', syncError: syncErrorMessage(error) })
        }
      }),
      renameApplication: (title) => {
        set((state) => {
          if (!state.application || !title.trim()) return state
          return { application: nextVersion({ ...state.application, title: title.trim() }, 'Application renamed.', 'user_edit') }
        })
        scheduleApplicationSync(get)
      },
      updateField: (fieldId, value) => {
        set((state) => {
          if (!state.application) return state
          const now = new Date().toISOString()
          const updated = {
            ...state.application,
            fields: state.application.fields.map((field) =>
              field.id === fieldId
                ? {
                    ...field,
                    value,
                    status: value ? ('confirmed' as const) : ('missing' as const),
                    source: 'user' as const,
                    updatedAt: now,
                  }
                : field,
            ),
          }
          return { application: nextVersion(updated, `Updated ${state.application.fields.find((field) => field.id === fieldId)?.label ?? 'application information'}.`, 'user_edit') }
        })
        scheduleApplicationSync(get)
      },
      updateStepStatus: (stepId, status, blockedReason) => {
        set((state) => {
          if (!state.application) return state
          return {
            application: nextVersion(
              {
                ...state.application,
                steps: state.application.steps.map((step) =>
                  step.id === stepId ? { ...step, status, blockedReason: status === 'blocked' ? blockedReason : undefined } : step,
                ),
              },
              `Updated step: ${state.application.steps.find((step) => step.id === stepId)?.title ?? 'application step'}.`,
              'user_edit',
            ),
          }
        })
        scheduleApplicationSync(get)
      },
      addStep: (step) => {
        set((state) => {
          if (!state.application) return state
          const nextStep: WorkflowStep = { ...step, id: crypto.randomUUID(), source: 'user', materialIds: [] }
          return { application: nextVersion({ ...state.application, steps: [...state.application.steps, nextStep] }, `Added step: ${step.title}.`, 'user_edit') }
        })
        scheduleApplicationSync(get)
      },
      updateMaterialStatus: (materialId, status) => {
        set((state) => {
          if (!state.application) return state
          const now = new Date().toISOString()
          return {
            application: nextVersion(
              {
                ...state.application,
                materials: state.application.materials.map((material) =>
                  material.id === materialId ? { ...material, status, updatedAt: now } : material,
                ),
              },
              `Updated material: ${state.application.materials.find((material) => material.id === materialId)?.title ?? 'material'}.`,
              'user_edit',
            ),
          }
        })
        scheduleApplicationSync(get)
      },
      updateMaterialNote: (materialId, note) => {
        set((state) => {
          if (!state.application) return state
          const now = new Date().toISOString()
          return {
            application: nextVersion(
              {
                ...state.application,
                materials: state.application.materials.map((material) =>
                  material.id === materialId ? { ...material, note, updatedAt: now } : material,
                ),
              },
              `Updated notes for ${state.application.materials.find((material) => material.id === materialId)?.title ?? 'material'}.`,
              'user_edit',
            ),
          }
        })
        scheduleApplicationSync(get)
      },
      recordMaterialFile: (materialId, fileName) => {
        set((state) => {
          if (!state.application) return state
          const now = new Date().toISOString()
          return {
            application: nextVersion(
              {
                ...state.application,
                materials: state.application.materials.map((material) =>
                  material.id === materialId
                    ? { ...material, note: `已选择文件：${fileName}`, status: 'ready', updatedAt: now }
                    : material,
                ),
              },
              `Selected a local file for ${state.application.materials.find((material) => material.id === materialId)?.title ?? 'material'}.`,
              'user_edit',
            ),
          }
        })
        scheduleApplicationSync(get)
      },
      clearMaterialFiles: (materialId) => {
        set((state) => {
          if (!state.application) return state
          const now = new Date().toISOString()
          return {
            application: nextVersion(
              {
                ...state.application,
                materials: state.application.materials.map((material) =>
                  material.id === materialId
                    ? { ...material, note: '', status: 'not_started', updatedAt: now }
                    : material,
                ),
              },
              `Removed all files from ${state.application.materials.find((material) => material.id === materialId)?.title ?? 'material'}.`,
              'user_edit',
            ),
          }
        })
        scheduleApplicationSync(get)
      },
      addMaterial: (material) => {
        set((state) => {
          if (!state.application) return state
          const nextMaterial: WorkflowMaterial = {
            ...material,
            id: crypto.randomUUID(),
            source: 'user',
            citations: [],
            updatedAt: new Date().toISOString(),
          }
          return { application: nextVersion({ ...state.application, materials: [...state.application.materials, nextMaterial] }, `Added material: ${material.title}.`, 'user_edit') }
        })
        scheduleApplicationSync(get)
      },
      proposeAssistantFacts: ({ sourceConversationId, sourceMessageId, facts, citations }) => {
        set((state) => {
          const application = state.application
          if (!application || application.proposals.some((proposal) => proposal.sourceMessageId === sourceMessageId)) return state

          const changes = Object.entries(facts)
            .map(([key, rawValue]) => {
              const fieldId = resolveFieldId(key)
              const field = application.fields.find((item) => item.id === fieldId)
              const proposedValue = displayValue(rawValue)
              if (!field || !proposedValue || field.value === proposedValue) return null
              return {
                id: crypto.randomUUID(),
                targetType: 'field' as const,
                targetId: field.id,
                operation: 'update' as const,
                severity: field.status === 'confirmed' && field.value ? ('conflict' as const) : ('requires_confirmation' as const),
                title: FACT_LABELS[key] ?? field.label,
                currentValue: field.value || 'Not provided',
                proposedValue,
                reason: 'The assistant extracted this information from the latest conversation.',
                impact: 'Accepting it may change related steps, materials or the application draft.',
                decision: 'pending' as const,
                citations: citations.filter((citation) => citation.url).slice(0, 2).map((citation) => ({ title: citation.title, url: citation.url })),
              }
            })
            .filter((change): change is NonNullable<typeof change> => Boolean(change))

          if (!changes.length) return state
          const proposal: WorkflowProposal = {
            id: crypto.randomUUID(),
            baseWorkflowVersion: application.version,
            sourceConversationId,
            sourceMessageId,
            sourceLabel: 'AI conversation',
            status: 'pending_review',
            changes,
            createdAt: new Date().toISOString(),
          }
          return {
            application: {
              ...application,
              proposals: [proposal, ...application.proposals],
              activities: [
                { id: crypto.randomUUID(), label: 'AI changes need review', detail: `${changes.length} suggested change${changes.length === 1 ? '' : 's'}.`, createdAt: proposal.createdAt },
                ...application.activities,
              ],
            },
          }
        })
        scheduleApplicationSync(get)
      },
      decideProposalChange: (proposalId, changeId, decision, editedValue) => {
        set((state) => {
          if (!state.application) return state
          return {
            application: {
              ...state.application,
              proposals: state.application.proposals.map((proposal) => {
                if (proposal.id !== proposalId) return proposal
                const changes = proposal.changes.map((change) =>
                  change.id === changeId ? { ...change, decision, editedValue } : change,
                )
                const pending = changes.some((change) => change.decision === 'pending')
                return { ...proposal, changes, status: pending ? 'partially_reviewed' : proposal.status }
              }),
            },
          }
        })
        scheduleApplicationSync(get)
      },
      applyProposal: (proposalId) => {
        set((state) => {
          const application = state.application
          if (!application) return state
          const proposal = application.proposals.find((item) => item.id === proposalId)
          if (!proposal || proposal.baseWorkflowVersion !== application.version || proposal.changes.some((change) => change.decision === 'pending')) return state

          const acceptedChanges = proposal.changes.filter((change) => change.decision === 'accept' || change.decision === 'edited')
          const now = new Date().toISOString()
          const updated: CaseWorkflow = {
            ...application,
            fields: application.fields.map((field) => {
              const change = acceptedChanges.find((item) => item.targetType === 'field' && item.targetId === field.id)
              if (!change) return field
              return {
                ...field,
                value: change.decision === 'edited' ? change.editedValue ?? change.proposedValue ?? '' : change.proposedValue ?? '',
                status: 'confirmed',
                source: 'conversation',
                updatedAt: now,
              }
            }),
            proposals: application.proposals.map((item) =>
              item.id === proposalId ? { ...item, status: 'accepted' } : item,
            ),
          }
          return { application: nextVersion(updated, `Confirmed ${acceptedChanges.length} AI-suggested change${acceptedChanges.length === 1 ? '' : 's'}.`, 'ai_proposal') }
        })
        scheduleApplicationSync(get)
      },
      rejectProposal: (proposalId) => {
        set((state) => {
          if (!state.application) return state
          return {
            application: {
              ...state.application,
              proposals: state.application.proposals.map((proposal) =>
                proposal.id === proposalId
                  ? { ...proposal, status: 'rejected', changes: proposal.changes.map((change) => ({ ...change, decision: 'reject' })) }
                  : proposal,
              ),
            },
          }
        })
        scheduleApplicationSync(get)
      },
    }),
    {
      name: 'ukvisacompass-current-application',
      version: 1,
      partialize: (state) => ({
        application: state.application,
        workflowCache: state.workflowCache,
      }),
      merge: (persistedState, currentState) => {
        const persisted = persistedState as Partial<ApplicationState>
        const workflowCache = Object.fromEntries(
          Object.entries(persisted.workflowCache ?? {}).map(([caseId, workflow]) => [
            caseId,
            reconcileApplicationTemplate(workflow),
          ]),
        )
        const application = persisted.application
          ? reconcileApplicationTemplate(persisted.application)
          : currentState.application
        return {
          ...currentState,
          ...persisted,
          application,
          applications: [],
          workflowCache: {
            ...workflowCache,
            ...(application ? { [application.id]: application } : {}),
          },
          isApplicationsLoading: false,
          applicationsError: null,
        }
      },
    },
  ),
)
