import { useEffect, useState } from 'react'
import type { AgentActivity, AgentRun } from '../../types/api'
import { getCurrentAgentActivity, normalizeAgentRun } from '../../features/chat/agentRun'

const toolStatusLabel: Record<AgentActivity['status'], string> = {
  started: 'Running',
  completed: 'Used',
  failed: 'Failed',
  skipped: 'Skipped',
}

function getLiveReasoningSummary(run: AgentRun) {
  const visibleSteps = [...run.thinkingSteps]
    .reverse()
    .filter((step) => step.text.trim())

  // The action reason is the model-authored, public explanation of why the
  // current tool call is useful. Other steps are safe fallbacks while the
  // first action is still being prepared.
  return (
    visibleSteps.find((step) => step.kind === 'action_reason')?.text.trim()
    ?? visibleSteps[0]?.text.trim()
    ?? getCurrentAgentActivity(run)?.label
    ?? run.label
  )
}

function getVisibleTools(run: AgentRun) {
  const tools = new Map<string, { activity: AgentActivity; count: number }>()

  for (const activity of run.activities) {
    if (activity.kind !== 'tool') continue

    const existing = tools.get(activity.name)
    tools.set(activity.name, {
      activity,
      count: (existing?.count ?? 0) + (existing?.activity.id === activity.id ? 0 : 1),
    })
  }

  return [...tools.values()]
}

function getToolCallCount(tools: ReturnType<typeof getVisibleTools>) {
  return tools.reduce((total, tool) => total + tool.count, 0)
}

function getLiveTools(tools: ReturnType<typeof getVisibleTools>) {
  const runningTools = tools.filter(({ activity }) => activity.status === 'started')
  if (runningTools.length) return runningTools

  const latestTool = tools.at(-1)
  return latestTool ? [latestTool] : []
}

function formatRunDuration(startedAt: string, updatedAt: string) {
  const elapsedMilliseconds = Date.parse(updatedAt) - Date.parse(startedAt)
  if (!Number.isFinite(elapsedMilliseconds) || elapsedMilliseconds < 0) return ''

  const totalSeconds = Math.max(1, Math.round(elapsedMilliseconds / 1000))
  if (totalSeconds < 60) return `${totalSeconds}s`

  const minutes = Math.floor(totalSeconds / 60)
  const seconds = totalSeconds % 60
  return seconds ? `${minutes}m ${seconds}s` : `${minutes}m`
}

function ToolSummary({
  tools,
  compact = false,
  emptyLabel = 'No tools were needed.',
}: {
  tools: ReturnType<typeof getVisibleTools>
  compact?: boolean
  emptyLabel?: string
}) {
  if (!tools.length) {
    return compact ? <p className="agent-run-record-empty">{emptyLabel}</p> : null
  }

  return (
    <ul className={compact ? 'agent-run-record-tools' : 'agent-thinking-tools'} aria-label="Tools used">
      {tools.map(({ activity, count }) => (
        <li data-status={activity.status} key={activity.name}>
          <span className="agent-thinking-tool-mark" aria-hidden="true" />
          <span>{activity.displayName || 'Assistant tool'}</span>
          {count > 1 ? <small>×{count}</small> : null}
          <span>{toolStatusLabel[activity.status]}</span>
        </li>
      ))}
    </ul>
  )
}

export function AgentActivityTimeline({ run }: { run: AgentRun }) {
  const normalizedRun = normalizeAgentRun(run)
  const visibleTools = getVisibleTools(normalizedRun)
  const liveTools = getLiveTools(visibleTools)
  const toolCallCount = getToolCallCount(visibleTools)
  const isActivelyThinking =
    normalizedRun.status === 'running' && normalizedRun.phase !== 'streaming'

  const [, forceTick] = useState(0)

  useEffect(() => {
    if (!isActivelyThinking) return
    const interval = setInterval(() => forceTick((t) => t + 1), 1000)
    return () => clearInterval(interval)
  }, [isActivelyThinking])

  if (isActivelyThinking) {
    const duration = formatRunDuration(normalizedRun.startedAt, new Date().toISOString())
    return (
      <section
        className="agent-thinking-live"
        aria-label="Assistant reasoning summary"
        aria-live="polite"
        aria-atomic="true"
      >
        <div className="agent-thinking-live-header">
          <span className="agent-thinking-pulse" aria-hidden="true" />
          <strong>
            Thinking
            <span className="agent-thinking-dots" aria-hidden="true">
              <i />
              <i />
              <i />
            </span>
          </strong>
          {duration ? <time className="agent-thinking-duration">{duration}</time> : null}
          <span className="agent-thinking-active-label">Searching</span>
        </div>
        <p>{getLiveReasoningSummary(normalizedRun)}</p>
        <ToolSummary tools={liveTools} />
      </section>
    )
  }

  const duration = formatRunDuration(normalizedRun.startedAt, normalizedRun.updatedAt)
  const summaryPrefix =
    normalizedRun.status === 'completed'
    || (normalizedRun.status === 'running' && normalizedRun.phase === 'streaming')
      ? 'Processed'
      : 'Stopped'

  return (
    <details className={`agent-run-record ${normalizedRun.status}`}>
      <summary>
        <span>
          {duration ? `${summaryPrefix} in ${duration}` : summaryPrefix}
          {toolCallCount > 0
            ? ` · ${toolCallCount} tool ${toolCallCount === 1 ? 'call' : 'calls'}`
            : ''}
        </span>
        <svg aria-hidden="true" viewBox="0 0 16 16">
          <path d="m4 6 4 4 4-4" />
        </svg>
      </summary>
      <div className="agent-run-record-content">
        <ToolSummary
          tools={visibleTools}
          compact
          emptyLabel={
            normalizedRun.status === 'completed'
              ? 'No tools were needed.'
              : 'The request stopped before a tool could run.'
          }
        />
      </div>
    </details>
  )
}
