import type { ApplicationFlowPolicySource } from '../../features/application/workflow-schema'

type ApplicationPolicySourcesProps = {
  sources: ApplicationFlowPolicySource[]
}

export function ApplicationPolicySources({ sources }: ApplicationPolicySourcesProps) {
  if (!sources.length) return null

  return (
    <details className="flow-policy-sources">
      <summary>
        <span>政策依据</span>
        <small>{sources.length} 个 GOV.UK 来源</small>
        <span aria-hidden="true">⌄</span>
      </summary>
      <div>
        {sources.map((source) => (
          <a href={source.url} target="_blank" rel="noreferrer" key={source.id}>
            <strong>{source.title}</strong>
            <small>
              {source.publisher}
              {source.updatedAt ? ` · 更新于 ${source.updatedAt}` : ''} ↗
            </small>
          </a>
        ))}
      </div>
    </details>
  )
}
