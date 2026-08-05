import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import {
  createVisaCase,
  deleteVisaCase,
  getCaseFormData,
  updateCaseFormData,
  updateVisaCase,
} from '../api/endpoints/cases.api'
import {
  applyApplicationProposal,
  decideApplicationProposalChange,
  rejectApplicationProposal,
} from '../api/endpoints/application-proposals.api'
import {
  cacheVisaCase,
  fetchApplicationMaterialFiles,
  fetchApplicationProposals,
  fetchVisaCase,
  fetchVisaCaseList,
  invalidateApplicationProposals,
  removeVisaCaseFromCache,
} from '../api/applicationQueries'
import type { ApiError } from '../api/axiosClient'
import { createWorkflowFromTemplate } from '../features/application/templates'
import type {
  CaseWorkflow,
  CreateApplicationInput,
  WorkflowChangeDecision,
  ApplicationFlowProgressStep,
  WorkflowMaterial,
  WorkflowMaterialStatus,
  WorkflowProposal,
  WorkflowStep,
  WorkflowStepStatus,
} from '../features/application/types'
import {
  getEffectiveWorkflowFieldStatus,
  isWorkflowFieldComplete,
} from '../features/application/types'
import type { ApplicationProposal, VisaCase, VisaCaseInput } from '../types/api'
import { useConversationStore } from './useConversationStore'
import { emitTelemetry } from '../features/telemetry'

export type ApplicationSyncStatus = 'idle' | 'syncing' | 'synced' | 'error'

type ApplicationState = {
  application?: CaseWorkflow
  applications: VisaCase[]
  workflowCache: Record<string, CaseWorkflow>
  isApplicationsLoading: boolean
  applicationsError: string | null
  syncStatus: ApplicationSyncStatus
  syncError: string | null
  dismissSyncError: () => void
  dirtyFieldIds: string[]
  formConflicts: string[]
  proposalActionStatus: Record<string, 'idle' | 'saving' | 'applying' | 'error'>
  proposalApplyKeys: Record<string, string>
  createApplication: (input: CreateApplicationInput) => Promise<void>
  initializeApplication: () => Promise<void>
  loadApplications: () => Promise<void>
  switchApplication: (caseId: string) => Promise<void>
  startNewApplication: () => void
  deleteApplication: (caseId: string) => Promise<void>
  synchronizeApplication: () => Promise<void>
  saveApplicationProgress: () => Promise<boolean>
  updateFlowProgress: (steps: ApplicationFlowProgressStep[]) => void
  renameApplication: (title: string) => void
  updateField: (fieldId: string, value: string) => void
  flushFormData: () => Promise<void>
  updateStepStatus: (stepId: string, status: WorkflowStepStatus, blockedReason?: string) => void
  addStep: (step: Omit<WorkflowStep, 'id' | 'source' | 'materialIds'>) => void
  updateMaterialStatus: (materialId: string, status: WorkflowMaterialStatus) => void
  updateMaterialNote: (materialId: string, note: string) => void
  recordMaterialFile: (materialId: string, fileName: string) => void
  clearMaterialFiles: (materialId: string) => void
  addMaterial: (material: Omit<WorkflowMaterial, 'id' | 'source' | 'updatedAt' | 'citations'>) => void
  upsertServerProposal: (proposal: ApplicationProposal) => void
  decideProposalChange: (proposalId: string, changeId: string, decision: WorkflowChangeDecision, editedValue?: string) => Promise<void>
  applyProposal: (proposalId: string) => Promise<void>
  rejectProposal: (proposalId: string) => Promise<void>
}

let caseMutationQueue: Promise<void> = Promise.resolve()
let applicationSyncTimer: ReturnType<typeof setTimeout> | undefined
let pendingApplicationSync: CaseWorkflow | undefined
let formDataSyncTimer: ReturnType<typeof setTimeout> | undefined

function enqueueCaseMutation(task: () => Promise<void>) {
  const result = caseMutationQueue.then(task, task)
  caseMutationQueue = result.catch(() => undefined)
  return result
}

function scheduleApplicationSync(get: () => ApplicationState) {
  pendingApplicationSync = get().application
  useApplicationStore.setState({ syncStatus: 'syncing', syncError: null })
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

function displayValue(value: unknown) {
  if (typeof value === 'boolean') return value ? 'Yes' : 'No'
  if (Array.isArray(value)) return value.join(', ')
  if (value === null || value === undefined) return ''
  return String(value)
}

function toWorkflowProposal(proposal: ApplicationProposal): WorkflowProposal {
  return {
    id: proposal.id,
    baseApplicationRevision: proposal.baseApplicationRevision,
    sourceConversationId: proposal.conversationId ?? undefined,
    sourceMessageId: proposal.sourceMessageId,
    sourceLabel: proposal.sourceLabel,
    status: proposal.status,
    changes: proposal.changes.map((change) => ({
      id: change.id,
      targetType: 'field',
      targetId: change.fieldId,
      operation: 'update',
      severity: change.severity,
      title: change.fieldLabel,
      currentValue: change.currentValue ?? undefined,
      proposedValue: change.proposedValue ?? undefined,
      editedValue: change.editedValue ?? undefined,
      reason: change.reason,
      decision: change.decision,
      citations: change.citations,
    })),
    createdAt: proposal.createdAt,
  }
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
    if (isWorkflowFieldComplete(field)) {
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

function workflowFromVisaCase(visaCase: VisaCase): CaseWorkflow {
  if (
    visaCase.workflow
    && visaCase.workflow.id === visaCase.id
    && Array.isArray(visaCase.workflow.fields)
    && Array.isArray(visaCase.workflow.steps)
    && Array.isArray(visaCase.workflow.materials)
  ) {
    const workflow = visaCase.workflow as unknown as CaseWorkflow
    return {
      ...workflow,
      fields: workflow.fields.map((field) => ({
        ...field,
        status: getEffectiveWorkflowFieldStatus(field),
      })),
      version: visaCase.applicationVersion,
      applicationRevision: visaCase.applicationRevision,
      applicationVersion: visaCase.applicationVersion,
      proposals: [],
    }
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
        status: 'confirmed',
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
    version: visaCase.applicationVersion,
    applicationRevision: visaCase.applicationRevision,
    applicationVersion: visaCase.applicationVersion,
  }
}

async function workflowWithServerProposals(visaCase: VisaCase) {
  let workflow = workflowFromVisaCase(visaCase)
  const [proposals, materialFiles] = await Promise.all([
    fetchApplicationProposals(visaCase.id),
    fetchApplicationMaterialFiles(visaCase.id),
  ])
  const uploadedMaterialIds = new Set(materialFiles.map((file) => file.materialId))
  const recoveredMaterials = workflow.materials.map((material) =>
    uploadedMaterialIds.has(material.id) && material.status !== 'ready'
      ? { ...material, status: 'ready' as const }
      : material,
  )
  const recoveredUploadState = recoveredMaterials.some(
    (material, index) => material !== workflow.materials[index],
  )

  if (recoveredUploadState) {
    workflow = { ...workflow, materials: recoveredMaterials }
    const recoveredCase = await updateVisaCase(
      visaCase.id,
      toVisaCaseInput(workflow),
    )
    cacheVisaCase(recoveredCase)
    workflow = workflowFromVisaCase(recoveredCase)
  }

  return {
    ...workflow,
    proposals: proposals.map(toWorkflowProposal),
  }
}

function syncErrorMessage(error: unknown) {
  return (error as ApiError)?.message || 'The application could not be synchronized with the development server.'
}

function withApplicationActivity(application: CaseWorkflow, summary: string, source: 'user_edit' | 'ai_proposal') {
  const now = new Date().toISOString()
  return {
    ...application,
    updatedAt: now,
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
      dismissSyncError: () => set({ syncError: null }),
      dirtyFieldIds: [],
      formConflicts: [],
      proposalActionStatus: {},
      proposalApplyKeys: {},
      createApplication: (input) => enqueueCaseMutation(async () => {
        set({ syncStatus: 'syncing', syncError: null })
        const draft = createWorkflowFromTemplate(input)
        try {
          const visaCase = await createVisaCase(toVisaCaseInput(draft))
          cacheVisaCase(visaCase)
          const application = await workflowWithServerProposals(visaCase)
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
            const response = await fetchVisaCaseList({ status: 'active', limit: 100, offset: 0 })
            const visaCase = response.items[0]
            set({
              application: visaCase ? await workflowWithServerProposals(visaCase) : undefined,
              applications: response.items,
              syncStatus: 'synced',
              syncError: null,
            })
            return
          }

          let visaCase: VisaCase
          try {
            visaCase = await fetchVisaCase(current.id)
            if (!visaCase.workflow) {
              visaCase = await updateVisaCase(current.id, toVisaCaseInput(current))
              cacheVisaCase(visaCase)
            }
          } catch (error) {
            if ((error as ApiError)?.status !== 404) throw error
            const response = await fetchVisaCaseList({ status: 'active', limit: 100, offset: 0 })
            const matching = response.items.find((item) => item.title === current.title && item.route === current.route)
              ?? response.items[0]
            visaCase = matching
              ? await updateVisaCase(matching.id, toVisaCaseInput(current))
              : await createVisaCase(toVisaCaseInput(current))
            cacheVisaCase(visaCase)
          }

          set({
            application: await workflowWithServerProposals(visaCase),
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
          const response = await fetchVisaCaseList({ status: 'active', limit: 100, offset: 0 })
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
      switchApplication: async (caseId) => {
        await get().flushFormData()
        return enqueueCaseMutation(async () => {
        const state = get()
        if (state.application?.id === caseId) return

        set({ isApplicationsLoading: true, applicationsError: null })
        try {
          const visaCase = state.applications.find((item) => item.id === caseId)
            ?? await fetchVisaCase(caseId)
          const target = await workflowWithServerProposals(visaCase)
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
        })
      },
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
          removeVisaCaseFromCache(caseId)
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
          cacheVisaCase(visaCase)
          set((state) => ({
            application: state.application
              ? {
                  ...state.application,
                  id: visaCase.id,
                  version: visaCase.applicationVersion,
                  applicationRevision: visaCase.applicationRevision,
                  applicationVersion: visaCase.applicationVersion,
                }
              : undefined,
            syncStatus: 'synced',
            syncError: null,
          }))
        } catch (error) {
          if ((error as ApiError)?.status === 404) {
            try {
              const visaCase = await createVisaCase(toVisaCaseInput(application))
              cacheVisaCase(visaCase)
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
      saveApplicationProgress: async () => {
        if (applicationSyncTimer) {
          clearTimeout(applicationSyncTimer)
          applicationSyncTimer = undefined
        }
        pendingApplicationSync = undefined

        await get().flushFormData()
        if (get().syncStatus === 'error') return false

        await get().synchronizeApplication()
        const saved = get().syncStatus === 'synced'
        emitTelemetry('application.saved', { status: saved ? 'completed' : 'failed', operation: 'save_progress' })
        return saved
      },
      updateFlowProgress: (steps) => {
        const application = get().application
        if (!application) return
        const current = application.flowProgress?.steps ?? []
        const unchanged =
          current.length === steps.length
          && current.every((item, index) =>
            item.id === steps[index]?.id
            && item.title === steps[index]?.title
            && item.status === steps[index]?.status,
          )
        if (unchanged) return

        const previousCompleted = current.filter((step) => step.status === 'completed').length
        const nextCompleted = steps.filter((step) => step.status === 'completed').length
        if (nextCompleted > previousCompleted) {
          emitTelemetry('application.step.completed', { operation: 'next_step', status: 'completed' })
        }

        set((state) => ({
          application: state.application
            ? {
                ...state.application,
                flowProgress: {
                  schemaVersion: 1,
                  steps,
                  updatedAt: new Date().toISOString(),
                },
              }
            : undefined,
        }))
        scheduleApplicationSync(get)
      },
      renameApplication: (title) => {
        set((state) => {
          if (!state.application || !title.trim()) return state
          return { application: withApplicationActivity({ ...state.application, title: title.trim() }, 'Application renamed.', 'user_edit') }
        })
        scheduleApplicationSync(get)
      },
      updateField: (fieldId, value) => {
        set((state) => {
          if (!state.application) return state
          const now = new Date().toISOString()
          return {
            application: {
              ...state.application,
              fields: state.application.fields.map((field) =>
                field.id === fieldId
                  ? {
                      ...field,
                      value,
                      status: value.trim() ? ('confirmed' as const) : ('missing' as const),
                      source: 'user' as const,
                      updatedAt: now,
                    }
                  : field,
              ),
              updatedAt: now,
            },
            syncStatus: 'syncing',
            syncError: null,
            dirtyFieldIds: state.dirtyFieldIds.includes(fieldId)
              ? state.dirtyFieldIds
              : [...state.dirtyFieldIds, fieldId],
            formConflicts: state.formConflicts.filter((id) => id !== fieldId),
          }
        })
        if (formDataSyncTimer) clearTimeout(formDataSyncTimer)
        formDataSyncTimer = setTimeout(() => {
          formDataSyncTimer = undefined
          void get().flushFormData()
        }, 500)
      },
      flushFormData: () => enqueueCaseMutation(async () => {
        if (formDataSyncTimer) {
          clearTimeout(formDataSyncTimer)
          formDataSyncTimer = undefined
        }
        const state = get()
        const application = state.application
        const dirtyFieldIds = [...state.dirtyFieldIds]
        if (!application || !dirtyFieldIds.length) return
        const values = Object.fromEntries(
          dirtyFieldIds.map((fieldId) => [
            fieldId,
            application.fields.find((field) => field.id === fieldId)?.value || null,
          ]),
        )
        set({ syncStatus: 'syncing', syncError: null })
        try {
          const formData = await updateCaseFormData(application.id, {
            baseApplicationRevision: application.applicationRevision,
            values,
          })
          set((latest) => {
            if (!latest.application || latest.application.id !== application.id) return latest
            const savedIds = dirtyFieldIds.filter((fieldId) => {
              const currentValue = latest.application?.fields.find((field) => field.id === fieldId)?.value || null
              return currentValue === values[fieldId]
            })
            return {
              application: {
                ...latest.application,
                version: formData.applicationVersion,
                applicationRevision: formData.applicationRevision,
                applicationVersion: formData.applicationVersion,
                templateId: formData.templateId,
                templateVersion: formData.templateVersion,
                updatedAt: new Date().toISOString(),
              },
              dirtyFieldIds: latest.dirtyFieldIds.filter((id) => !savedIds.includes(id)),
              formConflicts: latest.formConflicts.filter((id) => !savedIds.includes(id)),
              syncStatus: 'synced',
              syncError: null,
            }
          })
        } catch (error) {
          if ((error as ApiError)?.status === 409) {
            try {
              const authoritative = await getCaseFormData(application.id)
              set((latest) => {
                if (!latest.application || latest.application.id !== application.id) return latest
                const dirty = new Set(latest.dirtyFieldIds)
                return {
                  application: {
                    ...latest.application,
                    version: authoritative.applicationVersion,
                    applicationRevision: authoritative.applicationRevision,
                    applicationVersion: authoritative.applicationVersion,
                    fields: latest.application.fields.map((field) =>
                      dirty.has(field.id)
                        ? field
                        : {
                            ...field,
                            value: authoritative.values[field.id] ?? '',
                          },
                    ),
                  },
                  formConflicts: dirtyFieldIds,
                  syncStatus: 'error',
                  syncError: 'The application changed elsewhere. Review the highlighted fields and save again.',
                }
              })
              return
            } catch {
              // Keep the local dirty values and report the original conflict.
            }
          }
          set({
            syncStatus: 'error',
            syncError: syncErrorMessage(error),
          })
        }
      }),
      updateStepStatus: (stepId, status, blockedReason) => {
        set((state) => {
          if (!state.application) return state
          return {
            application: withApplicationActivity(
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
          return { application: withApplicationActivity({ ...state.application, steps: [...state.application.steps, nextStep] }, `Added step: ${step.title}.`, 'user_edit') }
        })
        scheduleApplicationSync(get)
      },
      updateMaterialStatus: (materialId, status) => {
        set((state) => {
          if (!state.application) return state
          const now = new Date().toISOString()
          return {
            application: withApplicationActivity(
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
            application: withApplicationActivity(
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
            application: withApplicationActivity(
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
            application: withApplicationActivity(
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
          return { application: withApplicationActivity({ ...state.application, materials: [...state.application.materials, nextMaterial] }, `Added material: ${material.title}.`, 'user_edit') }
        })
        scheduleApplicationSync(get)
      },
      upsertServerProposal: (serverProposal) => {
        set((state) => {
          if (!state.application || state.application.id !== serverProposal.caseId) return state
          const proposal = toWorkflowProposal(serverProposal)
          const exists = state.application.proposals.some((item) => item.id === proposal.id)
          return {
            application: {
              ...state.application,
              proposals: exists
                ? state.application.proposals.map((item) => item.id === proposal.id ? proposal : item)
                : [proposal, ...state.application.proposals],
            },
          }
        })
      },
      decideProposalChange: async (proposalId, changeId, decision, editedValue) => {
        if (decision === 'pending') return
        set((state) => ({
          proposalActionStatus: { ...state.proposalActionStatus, [proposalId]: 'saving' },
        }))
        try {
          const proposal = await decideApplicationProposalChange(proposalId, changeId, {
            decision,
            editedValue: decision === 'edited' ? editedValue ?? '' : undefined,
          })
          if (proposal.caseId) invalidateApplicationProposals(proposal.caseId)
          get().upsertServerProposal(proposal)
          set((state) => ({
            proposalActionStatus: { ...state.proposalActionStatus, [proposalId]: 'idle' },
          }))
        } catch (error) {
          set((state) => ({
            proposalActionStatus: { ...state.proposalActionStatus, [proposalId]: 'error' },
            syncError: syncErrorMessage(error),
          }))
        }
      },
      applyProposal: async (proposalId) => {
        const proposal = get().application?.proposals.find((item) => item.id === proposalId)
        if (!proposal) return
        const caseId = get().application?.id
        await get().flushFormData()
        set((state) => ({
          proposalActionStatus: { ...state.proposalActionStatus, [proposalId]: 'applying' },
          syncError: null,
        }))
        try {
          const idempotencyKey =
            get().proposalApplyKeys[proposalId] ?? crypto.randomUUID()
          set((state) => ({
            proposalApplyKeys: {
              ...state.proposalApplyKeys,
              [proposalId]: idempotencyKey,
            },
          }))
          const result = await applyApplicationProposal(proposalId, idempotencyKey)
          if (caseId) invalidateApplicationProposals(caseId)
          emitTelemetry('application.proposal.reviewed', { proposalAction: 'accepted', status: 'completed' })
          set((state) => {
            if (!state.application) return state
            const now = new Date().toISOString()
            return {
              application: {
                ...state.application,
                version: result.application.applicationVersion,
                applicationRevision: result.application.applicationRevision,
                applicationVersion: result.application.applicationVersion,
                fields: state.application.fields.map((field) => ({
                  ...field,
                  value: result.application.formData[field.id] ?? '',
                  status: result.application.formData[field.id] ? 'confirmed' : 'missing',
                  updatedAt: now,
                })),
                proposals: state.application.proposals.map((item) =>
                  item.id === proposalId ? { ...item, status: 'accepted' } : item,
                ),
                updatedAt: now,
              },
              proposalActionStatus: { ...state.proposalActionStatus, [proposalId]: 'idle' },
              dirtyFieldIds: [],
              formConflicts: [],
              syncStatus: 'synced',
            }
          })
          if (proposal.sourceConversationId) {
            useConversationStore.getState().appendMessage(proposal.sourceConversationId, {
              id: result.receipt.id,
              role: 'system',
              text: '',
              status: 'completed',
              createdAt: result.receipt.occurredAt,
              applicationAction: result.receipt,
            })
          }
        } catch (error) {
          const code = (error as ApiError)?.code
          set((state) => ({
            application: state.application
              ? {
                  ...state.application,
                  proposals: state.application.proposals.map((item) =>
                    item.id === proposalId
                      ? {
                          ...item,
                          status: code === 'proposal_stale' ? 'stale' : code === 'proposal_conflict' ? 'conflicted' : item.status,
                        }
                      : item,
                  ),
                }
              : undefined,
            proposalActionStatus: { ...state.proposalActionStatus, [proposalId]: 'error' },
            syncError: `${syncErrorMessage(error)} No changes were applied.`,
          }))
        }
      },
      rejectProposal: async (proposalId) => {
        set((state) => ({
          proposalActionStatus: { ...state.proposalActionStatus, [proposalId]: 'saving' },
        }))
        try {
          const proposal = await rejectApplicationProposal(proposalId)
          if (proposal.caseId) invalidateApplicationProposals(proposal.caseId)
          emitTelemetry('application.proposal.reviewed', { proposalAction: 'rejected', status: 'completed' })
          get().upsertServerProposal(proposal)
          set((state) => ({
            proposalActionStatus: { ...state.proposalActionStatus, [proposalId]: 'idle' },
          }))
        } catch (error) {
          set((state) => ({
            proposalActionStatus: { ...state.proposalActionStatus, [proposalId]: 'error' },
            syncError: `${syncErrorMessage(error)} No changes were applied.`,
          }))
        }
      },
    }),
    {
      name: 'ukvisacompass-current-application',
      version: 1,
      partialize: (state) => ({
        application: state.application,
        workflowCache: state.workflowCache,
        proposalApplyKeys: state.proposalApplyKeys,
      }),
      merge: (persistedState, currentState) => {
        const persisted = persistedState as Partial<ApplicationState>
        const workflowCache = Object.fromEntries(
          Object.entries(persisted.workflowCache ?? {}).map(([caseId, workflow]) => [
            caseId,
            workflow,
          ]),
        )
        const application = persisted.application
          ? {
              ...persisted.application,
              applicationRevision:
                persisted.application.applicationRevision ?? persisted.application.version ?? 1,
              applicationVersion:
                persisted.application.applicationVersion ?? persisted.application.version ?? 1,
              proposals: [],
            }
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
