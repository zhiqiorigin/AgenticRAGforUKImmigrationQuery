import type {
  ApplicationFlowPolicySource,
  ApplicationFlowStepConfig,
} from '../../features/application/workflow-schema'
import { ApplicationPolicySources } from './ApplicationPolicySources'
import './ApplicationFlowNavigation.css'

type ApplicationFlowNavigationProps = {
  title: string
  steps: ApplicationFlowStepConfig[]
  sources: ApplicationFlowPolicySource[]
  selectedStepId: string
  completedStepIds: Set<string>
  availableStepIds: Set<string>
  onSelectStep: (stepId: string) => void
}

export function ApplicationFlowNavigation({
  title,
  steps,
  sources,
  selectedStepId,
  completedStepIds,
  availableStepIds,
  onSelectStep,
}: ApplicationFlowNavigationProps) {
  const completedSteps = completedStepIds.size

  return (
    <aside className="guided-flow-nav" aria-label={`${title}步骤`}>
      <div className="guided-flow-progress">
        <span>申请完成度</span>
        <strong>{completedSteps}/{steps.length}</strong>
        <div>
          <span style={{ width: `${(completedSteps / steps.length) * 100}%` }} />
        </div>
      </div>
      <ApplicationPolicySources sources={sources} />
      <ol>
        {steps.map((step, index) => {
          const complete = completedStepIds.has(step.id)
          const available = availableStepIds.has(step.id)

          return (
            <li key={step.id}>
              <button
                type="button"
                data-active={step.id === selectedStepId}
                data-complete={complete}
                data-locked={!available}
                disabled={!available}
                onClick={() => onSelectStep(step.id)}
              >
                <span>{complete ? '✓' : index + 1}</span>
                <div>
                  <strong>{step.title}</strong>
                  <small>
                    {complete ? '已完成' : available ? '待处理' : '需先完成前置步骤'}
                  </small>
                </div>
              </button>
            </li>
          )
        })}
      </ol>
    </aside>
  )
}
