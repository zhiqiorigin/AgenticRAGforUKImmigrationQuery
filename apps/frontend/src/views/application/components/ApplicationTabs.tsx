import { APPLICATION_TABS, type ApplicationTab } from './applicationTabs.config'

type ApplicationTabsProps = {
  activeTab: ApplicationTab
  pendingProposalCount: number
  onChange: (tab: ApplicationTab) => void
}

export function ApplicationTabs({
  activeTab,
  pendingProposalCount,
  onChange,
}: ApplicationTabsProps) {
  return (
    <nav className="application-tabs" aria-label="申请流程导航">
      {APPLICATION_TABS.filter(
        (item) => item.id !== 'proposals' || pendingProposalCount > 0,
      ).map((item) => (
        <button
          type="button"
          data-active={activeTab === item.id}
          key={item.id}
          onClick={() => onChange(item.id)}
        >
          {item.label}
          {item.id === 'proposals' && pendingProposalCount ? (
            <span aria-label={`${pendingProposalCount} 项待确认变更`}>
              {pendingProposalCount}
            </span>
          ) : null}
        </button>
      ))}
    </nav>
  )
}
