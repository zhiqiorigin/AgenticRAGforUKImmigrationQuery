import type { ApplicationActivity } from '../../../features/application/types'
import './RecentActivityPanel.css'

type RecentActivityPanelProps = {
  title: string
  actionLabel: string
  activities: ApplicationActivity[]
  formatDate: (value: string) => string
  onOpen: () => void
}

export function RecentActivityPanel({ title, actionLabel, activities, formatDate, onOpen }: RecentActivityPanelProps) {
  return (
    <section className="overview-glass-panel overview-activity-panel">
      <header><h2>{title}</h2></header>
      <div className="overview-activity-list">
        {activities.map((activity) => (
          <article key={activity.id}>
            <span className="overview-activity-mark" aria-hidden="true">✓</span>
            <time>{formatDate(activity.createdAt)}</time>
            <strong>{activity.label}</strong>
            <p>{activity.detail}</p>
            <button type="button" onClick={onOpen}>{actionLabel} →</button>
          </article>
        ))}
      </div>
    </section>
  )
}
