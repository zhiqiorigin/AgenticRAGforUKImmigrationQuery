import type { ReactNode } from 'react'
import './ApplicationPageHeader.css'

type ApplicationPageHeaderProps = {
  title: string
  updatedAtLabel: string
  navigation: ReactNode
  onManageApplications: () => void
  onExport: () => void
}

export function ApplicationPageHeader({
  title,
  updatedAtLabel,
  navigation,
  onManageApplications,
  onExport,
}: ApplicationPageHeaderProps) {
  return (
    <header className="workspace-page-header application-header">
      <div className="application-header-copy">
        <div className="application-title-row">
          <span className="application-title-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24">
              <path d="M7 3.5h7l4 4v13H7z" />
              <path d="M14 3.5v4h4M9.5 12h5M9.5 15.5h5" />
            </svg>
          </span>
          <h1>{title}</h1>
          <button
            type="button"
            className="application-switch-trigger"
            aria-label="打开申请中心并切换申请"
            onClick={onManageApplications}
          >
            <svg
              className="application-switch-icon"
              aria-hidden="true"
              viewBox="0 0 16 16"
            >
              <path d="M2.5 5h9M9.5 2.75 11.75 5 9.5 7.25M13.5 11h-9M6.5 8.75 4.25 11l2.25 2.25" />
            </svg>
            <span>切换申请</span>
            <svg
              className="application-switch-chevron"
              aria-hidden="true"
              viewBox="0 0 12 12"
            >
              <path d="m3 4.5 3 3 3-3" />
            </svg>
          </button>
          <span className="application-header-divider" aria-hidden="true" />
          <p className="application-header-meta">
            <span className="application-saved-status">已保存</span>
            <time>更新于 {updatedAtLabel}</time>
          </p>
        </div>
      </div>
      {navigation}
      <div className="page-header-actions">
        <span
          className="development-disabled-action"
          tabIndex={0}
          aria-describedby="ask-ai-development-tooltip"
        >
          <button type="button" className="secondary-action" disabled>
            询问 AI
          </button>
          <span
            className="development-disabled-tooltip"
            id="ask-ai-development-tooltip"
            role="tooltip"
          >
            正在开发中
          </span>
        </span>
        <button type="button" className="primary-action" onClick={onExport}>
          导出
        </button>
      </div>
    </header>
  )
}
