import { useCallback, useEffect, useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import {
  getPolicyGraph,
  getPolicyPage,
  getPolicyPageRelations,
  getPolicySourceStatus,
  listPolicyPages,
  type ApiError,
} from '../../api'
import type { PolicyGraph, PolicyPage, PolicyPageRelations, PolicySourceStatus } from '../../types/api'

type PolicyViewMode = 'list' | 'graph'

export function PolicyLibraryView() {
  const [searchParams, setSearchParams] = useSearchParams()
  const [pages, setPages] = useState<PolicyPage[]>([])
  const [selectedPage, setSelectedPage] = useState<PolicyPage | null>(null)
  const [relations, setRelations] = useState<PolicyPageRelations | null>(null)
  const [graph, setGraph] = useState<PolicyGraph | null>(null)
  const [sourceStatus, setSourceStatus] = useState<PolicySourceStatus | null>(null)
  const [search, setSearch] = useState('')
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const category = searchParams.get('category') ?? ''
  const pageId = searchParams.get('pageId') ?? ''
  const view = (searchParams.get('view') === 'graph' ? 'graph' : 'list') satisfies PolicyViewMode

  const filteredPages = useMemo(() => {
    const normalized = search.trim().toLowerCase()
    if (!normalized) return pages
    return pages.filter((page) =>
      [page.title, page.category, page.subcategory, page.pageType, page.url]
        .filter(Boolean)
        .some((value) => String(value).toLowerCase().includes(normalized)),
    )
  }, [pages, search])

  const categories = useMemo(
    () => Array.from(new Set(pages.map((page) => page.category).filter((value): value is string => Boolean(value)))).sort(),
    [pages],
  )

  function updateQuery(next: { pageId?: string | null; category?: string | null; view?: PolicyViewMode }) {
    const params = new URLSearchParams(searchParams)
    Object.entries(next).forEach(([key, value]) => {
      if (!value) {
        params.delete(key)
      } else {
        params.set(key, value)
      }
    })
    setSearchParams(params)
  }

  const refresh = useCallback(async (signal?: AbortSignal) => {
    setIsLoading(true)
    setError(null)
    try {
      const [pageList, status, graphData] = await Promise.all([
        listPolicyPages({ category: category || undefined, limit: 100, offset: 0, signal }),
        getPolicySourceStatus(signal),
        getPolicyGraph(signal),
      ])
      setPages(pageList.items)
      setSourceStatus(status)
      setGraph(graphData)
      if (!pageId && pageList.items[0]) {
        setSelectedPage(pageList.items[0])
      }
    } catch (cause) {
      setError((cause as ApiError).message ?? 'Failed to load policy library')
    } finally {
      setIsLoading(false)
    }
  }, [category, pageId])

  useEffect(() => {
    const controller = new AbortController()
    void refresh(controller.signal)
    return () => controller.abort()
  }, [refresh])

  useEffect(() => {
    const controller = new AbortController()

    if (!pageId) {
      setRelations(null)
      return () => controller.abort()
    }

    void Promise.all([getPolicyPage(pageId, controller.signal), getPolicyPageRelations(pageId, controller.signal)])
      .then(([page, relationData]) => {
        setSelectedPage(page)
        setRelations(relationData)
      })
      .catch((cause) => {
        setError((cause as ApiError).message ?? 'Failed to load policy page')
      })

    return () => controller.abort()
  }, [pageId])

  return (
    <div className="workspace-grid policy-workspace">
      <section className="assistant-focus wide">
        <div>
          <p className="eyebrow">Policy sources</p>
          <h1>GOV.UK policy library</h1>
          <p className="header-copy">Read policy pages, inspect source status, and review page relationships used by citations.</p>
        </div>
      </section>

      <section className="dashboard-card wide">
        <div className="section-heading">
          <h2>Source status</h2>
          <div className="button-row">
            <button type="button" className={view === 'list' ? 'active' : ''} onClick={() => updateQuery({ view: 'list' })}>
              List
            </button>
            <button type="button" className={view === 'graph' ? 'active' : ''} onClick={() => updateQuery({ view: 'graph' })}>
              Graph
            </button>
            <button type="button" onClick={() => void refresh()}>
              Refresh
            </button>
          </div>
        </div>
        <div className="metric-strip">
          <div>
            <span>Status</span>
            <strong>{sourceStatus?.status ?? 'unknown'}</strong>
          </div>
          <div>
            <span>Pages</span>
            <strong>{sourceStatus?.pageCount ?? 0}</strong>
          </div>
          <div>
            <span>Version</span>
            <strong>{sourceStatus?.versionLabel ?? 'n/a'}</strong>
          </div>
        </div>
        {sourceStatus?.note ? <p className="muted">{sourceStatus.note}</p> : null}
        {error ? <div className="error-banner">{error}</div> : null}
        {isLoading ? <p className="muted">Loading policy sources...</p> : null}
      </section>

      <section className="dashboard-card wide">
        <div className="filter-row">
          <label>
            <span>Search</span>
            <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search policy title, category, or URL" />
          </label>
          <label>
            <span>Category</span>
            <select value={category} onChange={(event) => updateQuery({ category: event.target.value || null, pageId: null })}>
              <option value="">All categories</option>
              {categories.map((item) => (
                <option value={item} key={item}>
                  {item}
                </option>
              ))}
            </select>
          </label>
        </div>
      </section>

      {view === 'graph' ? (
        <section className="dashboard-card wide">
          <h2>Policy graph</h2>
          <div className="graph-list">
            {(graph?.nodes ?? []).slice(0, 40).map((node) => (
              <button
                type="button"
                key={node.id}
                className={node.id === pageId ? 'active' : ''}
                onClick={() => node.type === 'page' && updateQuery({ pageId: node.id, view: 'list' })}
              >
                <span>{node.type}</span>
                <strong>{node.label}</strong>
                <em>{node.category ?? 'GOV.UK'}</em>
              </button>
            ))}
          </div>
          <p className="muted">{graph ? `${graph.nodes.length} nodes · ${graph.edges.length} relationships` : 'No graph data loaded.'}</p>
        </section>
      ) : (
        <>
          <section className="dashboard-card policy-list-card">
            <h2>Policy pages</h2>
            <div className="policy-list">
              {filteredPages.map((page) => (
                <button
                  type="button"
                  key={page.id}
                  className={selectedPage?.id === page.id ? 'active' : ''}
                  onClick={() => updateQuery({ pageId: page.id })}
                >
                  <span>{page.category ?? page.pageType ?? 'GOV.UK'}</span>
                  <strong>{page.title}</strong>
                  <em>{page.subcategory ?? page.url}</em>
                </button>
              ))}
              {!filteredPages.length ? <p className="muted">No policy pages match the current filters.</p> : null}
            </div>
          </section>

          <section className="dashboard-card policy-detail-card">
            <div className="section-heading">
              <h2>Page detail</h2>
              {selectedPage?.url ? (
                <a className="text-link" href={selectedPage.url} target="_blank" rel="noreferrer">
                  Open GOV.UK
                </a>
              ) : null}
            </div>
            {selectedPage ? (
              <>
                <div className="detail-stack">
                  <strong>{selectedPage.title}</strong>
                  <span>{selectedPage.category ?? 'Uncategorised'}</span>
                  <span>{selectedPage.pageType ?? 'policy page'}</span>
                  <p>{selectedPage.url}</p>
                </div>
                <h3>Relations</h3>
                <div className="relation-grid">
                  <div>
                    <span>Parent</span>
                    <strong>{relations?.parent?.title ?? 'None'}</strong>
                  </div>
                  <div>
                    <span>Children</span>
                    <strong>{relations?.children.length ?? 0}</strong>
                  </div>
                  <div>
                    <span>Related</span>
                    <strong>{relations?.related.length ?? 0}</strong>
                  </div>
                </div>
                <div className="policy-list compact">
                  {(relations?.related ?? []).slice(0, 6).map((page) => (
                    <button type="button" key={page.id} onClick={() => updateQuery({ pageId: page.id })}>
                      <span>{page.category ?? 'Related'}</span>
                      <strong>{page.title}</strong>
                    </button>
                  ))}
                </div>
              </>
            ) : (
              <p className="muted">Select a policy page to inspect details and relationships.</p>
            )}
          </section>
        </>
      )}
    </div>
  )
}
