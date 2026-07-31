import type { CSSProperties } from 'react'
import { SafeMarkdown } from '../../../components/markdown/SafeMarkdown'
import type { PolicyPage } from '../../../types/api'

export type PolicyDocumentOrigin = {
  x: number
  y: number
}

type PolicyDocumentContentBaseProps = {
  isLoading: boolean
  page: PolicyPage | null
}

type PolicyDocumentContentProps = PolicyDocumentContentBaseProps & (
  | {
      variant: 'drawer'
      onClose: () => void
      origin?: PolicyDocumentOrigin | null
    }
  | {
      variant: 'page'
    }
)

function formatPolicyDate(value?: string) {
  if (!value) return null
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return null
  return new Intl.DateTimeFormat('en-GB', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  }).format(date)
}

function formatPageType(value?: string | null) {
  if (!value) return 'Guidance'
  if (value.toLowerCase() === 'guide') return 'Guidance'
  return value
    .replace(/[-_]+/g, ' ')
    .replace(/\b\w/g, (character) => character.toUpperCase())
}

function PolicyDocumentHeader({
  page,
  variant,
}: {
  page: PolicyPage | null
  variant: PolicyDocumentContentProps['variant']
}) {
  const capturedAt = formatPolicyDate(page?.lastCrawledAt)
  const updatedAt = formatPolicyDate(page?.lastUpdatedAt)

  return (
    <header className={`policy-document-header policy-document-header--${variant}`}>
      <div className="policy-document-heading">
        <span className="policy-document-type">{formatPageType(page?.pageType)}</span>
        <h2>{page?.title ?? 'Policy content'}</h2>
      </div>
      {page ? (
        <dl className="policy-document-metadata">
          <div>
            <dt>From:</dt>
            <dd>
              {page.url ? <a href={page.url} target="_blank" rel="noreferrer">GOV.UK</a> : 'GOV.UK'}
            </dd>
          </div>
          {capturedAt ? (
            <div>
              <dt>Snapshot captured:</dt>
              <dd><time dateTime={page.lastCrawledAt}>{capturedAt}</time></dd>
            </div>
          ) : null}
          {updatedAt ? (
            <div>
              <dt>Snapshot updated:</dt>
              <dd><time dateTime={page.lastUpdatedAt}>{updatedAt}</time></dd>
            </div>
          ) : null}
        </dl>
      ) : null}
    </header>
  )
}

function PolicyDocumentBody({
  page,
  variant,
}: {
  page: PolicyPage
  variant: PolicyDocumentContentProps['variant']
}) {
  return (
    <>
      {page.content ? (
        <SafeMarkdown
          className={`policy-document-markdown policy-document-markdown--${variant}`}
          content={page.content}
        />
      ) : (
        <div className="large-empty">
          <strong>Policy content is not available</strong>
          <p>Open the GOV.UK source to read the current policy wording.</p>
        </div>
      )}
      <div className="policy-source-actions">
        {page.url ? (
          <a
            className="policy-source-link"
            href={page.url}
            target="_blank"
            rel="noreferrer"
          >
            View original on GOV.UK ↗
          </a>
        ) : null}
      </div>
    </>
  )
}

export function PolicyDocumentContent(props: PolicyDocumentContentProps) {
  const { isLoading, page, variant } = props

  if (variant === 'drawer') {
    const panelStyle = props.origin
      ? {
          '--policy-detail-origin-x': `${props.origin.x}px`,
          '--policy-detail-origin-y': `${props.origin.y}px`,
        } as CSSProperties
      : undefined

    return (
      <aside
        className="policy-graph-detail-panel"
        aria-label="Selected policy page"
        style={panelStyle}
      >
        <button className="policy-document-close" type="button" aria-label="Close policy detail" onClick={props.onClose}>
          <svg viewBox="0 0 20 20" aria-hidden="true">
            <path d="M4 4l12 12M16 4L4 16" />
          </svg>
        </button>
        <div className="policy-graph-detail-scroll">
          <PolicyDocumentHeader page={page} variant={variant} />
          {isLoading ? (
            <div className="content-loading">Loading policy content…</div>
          ) : page ? (
            <PolicyDocumentBody page={page} variant={variant} />
          ) : (
            <div className="large-empty">
              <strong>Policy page unavailable</strong>
              <p>Close this panel and choose another node.</p>
            </div>
          )}
        </div>
      </aside>
    )
  }

  return (
    <article className="policy-content-panel">
      {isLoading ? (
        <div className="content-loading">Loading policy content…</div>
      ) : page ? (
        <>
          <PolicyDocumentHeader page={page} variant={variant} />
          <PolicyDocumentBody page={page} variant={variant} />
        </>
      ) : (
        <div className="large-empty">
          <strong>Select a policy page</strong>
          <p>Choose a page from the policy list to read its content.</p>
        </div>
      )}
    </article>
  )
}
