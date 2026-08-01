import { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import type { VisaCase } from '../../../types/api'

type ApplicationManagerDrawerProps = {
  applications: VisaCase[]
  currentApplicationId?: string
  isLoading: boolean
  error: string | null
  resolveText: (value: string) => string
  formatDate: (value: string) => string
  onClose: () => void
  onCreate: () => void
  onSwitch: (caseId: string) => Promise<void>
  onDelete: (caseId: string) => Promise<void>
}

export function ApplicationManagerDrawer({
  applications,
  currentApplicationId,
  isLoading,
  error,
  resolveText,
  formatDate,
  onClose,
  onCreate,
  onSwitch,
  onDelete,
}: ApplicationManagerDrawerProps) {
  const [pendingDelete, setPendingDelete] = useState<VisaCase>()

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        if (pendingDelete) setPendingDelete(undefined)
        else onClose()
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [onClose, pendingDelete])

  const createApplication = () => {
    onCreate()
    onClose()
  }

  const switchApplication = async (caseId: string) => {
    await onSwitch(caseId)
    onClose()
  }

  const deleteApplication = async () => {
    if (!pendingDelete) return
    await onDelete(pendingDelete.id)
    setPendingDelete(undefined)
  }

  return createPortal(
    <div
      className="application-manager-backdrop"
      role="presentation"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose()
      }}
    >
      <aside
        className="application-manager-drawer"
        role="dialog"
        aria-modal="true"
        aria-labelledby="application-manager-title"
      >
        <header>
          <div>
            <span className="page-kicker">申请中心</span>
            <h2 id="application-manager-title">我的申请</h2>
            <p>不同签证类型使用独立申请，不会混合字段和材料。</p>
          </div>
          <button
            type="button"
            className="icon-close"
            aria-label="关闭申请中心"
            onClick={onClose}
            autoFocus
          >
            ×
          </button>
        </header>

        <button
          type="button"
          className="application-manager-create"
          onClick={createApplication}
        >
          <span aria-hidden="true">＋</span>
          <strong>新建另一份申请</strong>
        </button>

        <div className="application-manager-list" aria-live="polite">
          {isLoading && !applications.length ? (
            <div className="application-manager-state">正在加载申请…</div>
          ) : null}
          {error ? (
            <div className="application-manager-state application-manager-error" role="alert">
              {error}
            </div>
          ) : null}
          {!isLoading && !applications.length ? (
            <div className="application-manager-state">
              <strong>还没有活动申请</strong>
              <p>创建一份申请后，可以在这里进行切换。</p>
            </div>
          ) : null}
          {applications.map((visaCase) => {
            const isCurrent = visaCase.id === currentApplicationId
            return (
              <article data-active={isCurrent} key={visaCase.id}>
                <button
                  type="button"
                  className="application-manager-open"
                  disabled={isLoading || isCurrent}
                  onClick={() => void switchApplication(visaCase.id)}
                >
                  <span className="application-manager-route" aria-hidden="true">
                    {(resolveText(visaCase.route ?? 'Visa')).slice(0, 1)}
                  </span>
                  <span>
                    <strong>{visaCase.title}</strong>
                    <small>
                      {resolveText(visaCase.route ?? '签证类型待确认')}
                      {' · '}
                      {resolveText(visaCase.stage ?? 'preparing')}
                    </small>
                    <time>更新于 {formatDate(visaCase.updatedAt)}</time>
                  </span>
                  {isCurrent ? <em>当前</em> : <em>打开</em>}
                </button>
                <button
                  type="button"
                  className="application-manager-delete"
                  aria-label={`删除申请：${visaCase.title}`}
                  disabled={isLoading}
                  onClick={() => setPendingDelete(visaCase)}
                >
                  删除
                </button>
              </article>
            )
          })}
        </div>

        {pendingDelete ? (
          <section className="application-delete-confirm" role="alertdialog" aria-modal="true">
            <h3>删除这份申请？</h3>
            <p>
              “{pendingDelete.title}”及其版本记录、材料记录和导出记录将被永久删除。
              已上传的原始文件也会一并清除，此操作无法撤销。
            </p>
            <div>
              <button
                type="button"
                className="secondary-action"
                onClick={() => setPendingDelete(undefined)}
              >
                取消
              </button>
              <button
                type="button"
                className="danger-action"
                disabled={isLoading}
                onClick={() => void deleteApplication()}
              >
                {isLoading ? '正在删除…' : '确认删除'}
              </button>
            </div>
          </section>
        ) : null}
      </aside>
    </div>,
    document.body,
  )
}
