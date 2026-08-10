import type { AgentActivity, AgentRun, PublicAgentEvent } from '../../types/api'

function eventTimestamp(event: PublicAgentEvent): string {
  return event.timestamp ?? new Date().toISOString()
}

export function normalizeAgentRun(run: AgentRun): AgentRun {
  return {
    ...run,
    activities: Array.isArray(run.activities) ? run.activities : [],
    thinkingSteps: Array.isArray(run.thinkingSteps) ? run.thinkingSteps : [],
    retrievalStages: Array.isArray(run.retrievalStages) ? run.retrievalStages : [],
    evidenceSourceCount: run.evidenceSourceCount ?? 0,
    verificationStatus: run.verificationStatus ?? 'idle',
  }
}

function createRun(event: PublicAgentEvent): AgentRun {
  return {
    runId: event.runId,
    status: 'running',
    label: event.type === 'run_started' ? event.label : 'Preparing your answer',
    startedAt: eventTimestamp(event),
    updatedAt: eventTimestamp(event),
    lastSequence: event.sequence,
    activities: [],
    thinkingSteps: [],
    retrievalStages: [],
    evidenceSourceCount: 0,
    verificationStatus: 'idle',
  }
}

function upsertActivity(
  activities: AgentActivity[],
  event: PublicAgentEvent & { type: 'activity' },
): AgentActivity[] {
  const existingIndex = activities.findIndex((activity) => activity.id === event.activityId)

  if (existingIndex < 0) {
    return [
      ...activities,
      {
        id: event.activityId,
        kind: event.kind,
        name: event.name,
        status: event.status,
        label: event.label,
        displayName: event.displayName,
        detail: event.detail,
        firstSequence: event.sequence,
        lastSequence: event.sequence,
        startedAt: eventTimestamp(event),
        updatedAt: eventTimestamp(event),
      },
    ]
  }

  const existing = activities[existingIndex]
  const updated: AgentActivity = {
    ...existing,
    status: event.status,
    label: event.label,
    displayName: event.displayName ?? existing.displayName,
    detail: event.detail,
    lastSequence: event.sequence,
    updatedAt: eventTimestamp(event),
  }

  return activities.map((activity, index) => (index === existingIndex ? updated : activity))
}

export function applyPublicAgentEvent(
  currentRun: AgentRun | undefined,
  event: PublicAgentEvent,
): AgentRun {
  if (currentRun && (currentRun.runId !== event.runId || event.sequence <= currentRun.lastSequence)) {
    return currentRun
  }

  const run = currentRun ? normalizeAgentRun(currentRun) : createRun(event)
  const nextRun: AgentRun = {
    ...run,
    updatedAt: eventTimestamp(event),
    lastSequence: event.sequence,
  }

  if (event.type === 'run_started') {
    return { ...nextRun, label: event.label, status: 'running' }
  }

  if (event.type === 'activity') {
    return {
      ...nextRun,
      label: event.label,
      activities: upsertActivity(run.activities, event),
    }
  }

  if (event.type === 'agent.status') {
    return { ...nextRun, label: event.label, phase: event.phase }
  }

  if (
    event.type === 'thinking.started'
    || event.type === 'thinking.delta'
    || event.type === 'thinking.completed'
  ) {
    const existing = run.thinkingSteps.find((step) => step.id === event.stepId)
    const updated = {
      id: event.stepId,
      iteration: event.iteration,
      kind: event.summaryKind,
      text: `${existing?.text ?? ''}${event.delta}`,
      completed: event.type === 'thinking.completed' || event.isFinal,
    }
    return {
      ...nextRun,
      thinkingSteps: existing
        ? run.thinkingSteps.map((step) => (step.id === event.stepId ? updated : step))
        : [...run.thinkingSteps, updated],
    }
  }

  if (event.type === 'evidence.updated') {
    return { ...nextRun, evidenceSourceCount: event.acceptedSourceCount }
  }

  if (event.type === 'retrieval.stage') {
    const nextStage = {
      stage: event.stage,
      status: event.status,
      candidateCount: event.candidateCount,
    }
    const exists = run.retrievalStages.some((item) => item.stage === event.stage)
    return {
      ...nextRun,
      retrievalStages: exists
        ? run.retrievalStages.map((item) => (item.stage === event.stage ? nextStage : item))
        : [...run.retrievalStages, nextStage],
    }
  }

  if (event.type === 'verification.started') {
    return { ...nextRun, verificationStatus: 'running', phase: 'verifying' }
  }

  if (event.type === 'verification.retrying') {
    return { ...nextRun, verificationStatus: 'retrying', phase: 'verifying' }
  }

  if (event.type === 'verification.completed') {
    return { ...nextRun, verificationStatus: 'accepted', phase: 'verifying' }
  }

  if (event.type === 'answer.started') {
    return { ...nextRun, answerId: event.answerId, phase: 'streaming' }
  }

  if (event.type === 'final') {
    return { ...nextRun, status: 'completed', label: 'Answer ready' }
  }

  if (event.type === 'error') {
    return { ...nextRun, status: event.error.status, label: event.error.message }
  }

  return nextRun
}

export function finishAgentRun(
  currentRun: AgentRun | undefined,
  status: AgentRun['status'],
  label: string,
): AgentRun | undefined {
  if (!currentRun) return undefined

  return {
    ...currentRun,
    status,
    label,
    updatedAt: new Date().toISOString(),
  }
}

export function getCurrentAgentActivity(run: AgentRun): AgentActivity | undefined {
  return [...normalizeAgentRun(run).activities]
    .reverse()
    .find((activity) => activity.status === 'started')
    ?? run.activities.at(-1)
}
