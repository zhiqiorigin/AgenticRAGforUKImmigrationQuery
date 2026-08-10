import { useMemo, useState } from 'react'
import type { WorkflowVersion } from '../../../features/application/types'
import './ApplicationHistoryPanel.css'

type ApplicationHistoryPanelProps = {
  versions: WorkflowVersion[]
  currentVersion: number
  resolveText: (value: string) => string
  formatDate: (value: string) => string
}

type VersionGroup = {
  id: string
  versions: WorkflowVersion[]
}

const EDIT_SESSION_WINDOW_MS = 30 * 60 * 1000
const DEFAULT_VISIBLE_GROUPS = 8

function groupVersions(versions: WorkflowVersion[]): VersionGroup[] {
  return versions.reduce<VersionGroup[]>((groups, version) => {
    const activeGroup = groups.at(-1)
    const previousVersion = activeGroup?.versions.at(-1)
    const belongsToActiveEditSession = Boolean(
      activeGroup
      && previousVersion
      && version.source === 'user_edit'
      && previousVersion.source === 'user_edit'
      && Math.abs(
        new Date(previousVersion.createdAt).getTime()
        - new Date(version.createdAt).getTime(),
      ) <= EDIT_SESSION_WINDOW_MS,
    )

    if (belongsToActiveEditSession && activeGroup) {
      activeGroup.versions.push(version)
      return groups
    }

    groups.push({
      id: `${version.version}-${version.createdAt}`,
      versions: [version],
    })
    return groups
  }, [])
}

function versionLabel(versions: WorkflowVersion[]) {
  const versionNumbers = versions.map((version) => version.version)
  const newest = Math.max(...versionNumbers)
  const oldest = Math.min(...versionNumbers)
  return newest === oldest ? `v${newest}` : `v${oldest}–v${newest}`
}

function displaySummary(summary: string) {
  const updatedField = summary.match(/^Updated (.+)\.$/)
  if (updatedField) return `更新：${updatedField[1]}`

  const selectedFile = summary.match(/^Selected a local file for (.+)\.$/)
  if (selectedFile) return `选择文件：${selectedFile[1]}`

  const updatedMaterial = summary.match(/^Updated material: (.+)\.$/)
  if (updatedMaterial) return `更新材料：${updatedMaterial[1]}`

  if (summary === 'Application renamed.') return '修改申请名称'
  if (summary === 'Application created from the route template.') return '根据签证路线模板创建申请'
  return summary
}

export function ApplicationHistoryPanel({
  versions,
  currentVersion,
  resolveText,
  formatDate,
}: ApplicationHistoryPanelProps) {
  const [showAll, setShowAll] = useState(false)
  const [expandedGroupIds, setExpandedGroupIds] = useState<Set<string>>(new Set())
  const groups = useMemo(() => groupVersions(versions), [versions])
  const visibleGroups = showAll ? groups : groups.slice(0, DEFAULT_VISIBLE_GROUPS)
  const hiddenGroupCount = groups.length - visibleGroups.length

  const toggleGroup = (groupId: string) => {
    setExpandedGroupIds((current) => {
      const next = new Set(current)
      if (next.has(groupId)) next.delete(groupId)
      else next.add(groupId)
      return next
    })
  }

  return (
    <section className="tab-panel">
      <header className="tab-section-header">
        <div>
          <span className="page-kicker">修改记录</span>
          <h2>申请编辑历史</h2>
          <p>
            30 分钟内的连续自动保存会合并为一个编辑批次；原始审计记录仍完整保留。
          </p>
        </div>
      </header>
      <div className="version-list">
        {visibleGroups.map((group) => {
          const newestVersion = group.versions[0]
          const isCurrent = group.versions.some(
            (version) => version.version === currentVersion,
          )
          const isExpanded = expandedGroupIds.has(group.id)
          const isEditSession = group.versions.length > 1

          return (
            <article key={group.id}>
              <span className="version-number">{versionLabel(group.versions)}</span>
              <div className="version-summary">
                <strong>
                  {isEditSession
                    ? `${group.versions.length} 项修改已自动保存`
                    : displaySummary(resolveText(newestVersion.summary))}
                </strong>
                <p>
                  {resolveText(newestVersion.source)} · {formatDate(newestVersion.createdAt)}
                </p>
              </div>
              <div className="version-actions">
                {isCurrent ? <span className="current-version">当前记录</span> : null}
                {isEditSession ? (
                  <button
                    type="button"
                    className="text-action"
                    aria-expanded={isExpanded}
                    onClick={() => toggleGroup(group.id)}
                  >
                    {isExpanded ? '收起明细' : `查看 ${group.versions.length} 项明细`}
                  </button>
                ) : null}
              </div>
              {isExpanded ? (
                <ol className="version-group-details">
                  {group.versions.map((version) => (
                    <li key={`${version.version}-${version.createdAt}`}>
                      <span>v{version.version}</span>
                      <strong>{displaySummary(resolveText(version.summary))}</strong>
                      <time>{formatDate(version.createdAt)}</time>
                    </li>
                  ))}
                </ol>
              ) : null}
            </article>
          )
        })}
      </div>
      {hiddenGroupCount > 0 ? (
        <button
          type="button"
          className="history-show-more"
          onClick={() => setShowAll(true)}
        >
          显示更早的 {hiddenGroupCount} 个编辑批次
        </button>
      ) : showAll && groups.length > DEFAULT_VISIBLE_GROUPS ? (
        <button
          type="button"
          className="history-show-more"
          onClick={() => setShowAll(false)}
        >
          收起较早记录
        </button>
      ) : null}
    </section>
  )
}
