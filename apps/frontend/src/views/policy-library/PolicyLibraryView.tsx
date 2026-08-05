import { lazy, Suspense, useCallback, useEffect, useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { type ApiError } from '../../api'
import { fetchPolicyGraph, fetchPolicyPage, fetchPolicyPageList } from '../../api/applicationQueries'
import type { PolicyGraph, PolicyPage } from '../../types/api'
import { useTranslation } from '../../i18n/useTranslation'
import { ContentSkeleton } from '../../components/feedback/ContentSkeleton'
import {
  PolicyDocumentContent,
  type PolicyDocumentOrigin,
} from './components/PolicyDocumentContent'

type PolicyViewMode = 'hierarchy' | 'graph'

const loadPolicyGraphCanvas = () => import('../../features/policy-graph').then((module) => ({
  default: module.PolicyGraphCanvas,
}))
const PolicyGraphCanvas = lazy(loadPolicyGraphCanvas)

const POLICY_CATEGORIES = [
  { slug: 'what-you-need-to-do', label: 'What you need to do', copy: 'Check visas, ETA, eVisa, status and practical immigration actions.' },
  { slug: 'tourist-short-stay-visas', label: 'Visit the UK', copy: 'Tourism, business visits, transit and other short stays.' },
  { slug: 'work-visas', label: 'Work in the UK', copy: 'Sponsored work, Graduate, Global Talent and other work routes.' },
  { slug: 'student-visas', label: 'Study in the UK', copy: 'Student and Child Student routes and study requirements.' },
  { slug: 'family-visas', label: 'Family in the UK', copy: 'Partner, spouse, dependant and family member routes.' },
  { slug: 'eu-eea-swiss', label: 'EU, EEA and Swiss citizens', copy: 'Settlement Scheme, family permits and frontier workers.' },
  { slug: 'ukrainian-nationals', label: 'Ukrainians and their families', copy: 'Ukraine schemes, extensions and family information.' },
  { slug: 'commonwealth-british-nationals-overseas', label: 'Commonwealth and BNO', copy: 'BNO, ancestry and right of abode guidance.' },
  { slug: 'settle-in-the-uk', label: 'Live permanently in the UK', copy: 'Settlement, indefinite leave and citizenship pathways.' },
  { slug: 'asylum', label: 'Protection and asylum', copy: 'Claiming asylum, the process and available support.' },
  { slug: 'immigration-appeals', label: 'Appeals and status problems', copy: 'Appeals, reviews, refusals and immigration status issues.' },
  { slug: 'arriving-in-the-uk', label: 'Travelling to the UK', copy: 'Border control, customs, belongings and arrival rules.' },
] as const

function categoryLabel(slug?: string | null) {
  return POLICY_CATEGORIES.find((category) => category.slug === slug)?.label ?? slug ?? 'GOV.UK policy'
}

function scheduleBackgroundTask(callback: () => void) {
  window.requestAnimationFrame(() => {
    const idleWindow = window as Window & {
      requestIdleCallback?: (task: () => void, options?: { timeout: number }) => number
    }
    if (idleWindow.requestIdleCallback) {
      idleWindow.requestIdleCallback(callback, { timeout: 1200 })
      return
    }
    window.setTimeout(callback, 120)
  })
}

export function PolicyLibraryView() {
  const { t } = useTranslation()
  const [searchParams, setSearchParams] = useSearchParams()
  const [pages, setPages] = useState<PolicyPage[]>([])
  const [selectedPage, setSelectedPage] = useState<PolicyPage | null>(null)
  const [graph, setGraph] = useState<PolicyGraph | null>(null)
  const [search, setSearch] = useState('')
  const [isGraphLoading, setIsGraphLoading] = useState(true)
  const [isListLoading, setIsListLoading] = useState(false)
  const [graphError, setGraphError] = useState<string | null>(null)
  const [listError, setListError] = useState<string | null>(null)
  const [detailLoading, setDetailLoading] = useState(false)
  const [graphDetailOrigin, setGraphDetailOrigin] = useState<PolicyDocumentOrigin | null>(null)
  const [error, setError] = useState<string | null>(null)

  const category = searchParams.get('category') ?? ''
  const pageId = searchParams.get('pageId') ?? ''
  const requestedView = searchParams.get('view')
  const view: PolicyViewMode = requestedView === 'hierarchy' ? 'hierarchy' : 'graph'
  const isNavigatorHome = !category && !pageId
  const isPolicyListPending = isGraphLoading || isListLoading

  const updateQuery = useCallback((next: { category?: string | null; pageId?: string | null; view?: PolicyViewMode }) => {
    const params = new URLSearchParams(searchParams)
    Object.entries(next).forEach(([key, value]) => value ? params.set(key, value) : params.delete(key))
    setSearchParams(params)
  }, [searchParams, setSearchParams])

  const loadPolicyLists = useCallback(async (signal?: AbortSignal) => {
    setIsListLoading(true)
    setListError(null)
    try {
      const firstPageList = await fetchPolicyPageList({ limit: 100, offset: 0 })
      if (signal?.aborted) return
      setPages(firstPageList.items)
      const remainingOffsets = Array.from(
        { length: Math.max(0, Math.ceil(firstPageList.total / 100) - 1) },
        (_, index) => (index + 1) * 100,
      )
      const remainingPageLists = await Promise.all(
        remainingOffsets.map((offset) => fetchPolicyPageList({ limit: 100, offset })),
      )
      if (signal?.aborted) return
      setPages([firstPageList, ...remainingPageLists].flatMap((pageList) => pageList.items))
    } catch (cause) {
      if (signal?.aborted) return
      setListError((cause as ApiError).message ?? 'Policy pages are temporarily unavailable.')
    } finally {
      if (!signal?.aborted) setIsListLoading(false)
    }
  }, [])

  const loadPolicies = useCallback(async (signal?: AbortSignal) => {
    setIsGraphLoading(true)
    setGraphError(null)
    setError(null)
    try {
      const [graphData] = await Promise.all([fetchPolicyGraph(), loadPolicyGraphCanvas()])
      if (!signal?.aborted) setGraph(graphData)
    } catch (cause) {
      if (!signal?.aborted) setGraphError((cause as ApiError).message ?? 'The policy graph is temporarily unavailable.')
    } finally {
      if (!signal?.aborted) {
        setIsGraphLoading(false)
        setIsListLoading(true)
        scheduleBackgroundTask(() => void loadPolicyLists(signal))
      }
    }
  }, [loadPolicyLists])

  useEffect(() => {
    const controller = new AbortController()
    void loadPolicies(controller.signal)
    return () => controller.abort()
  }, [loadPolicies])

  useEffect(() => {
    const controller = new AbortController()
    if (!pageId) {
      setSelectedPage(null)
      return () => controller.abort()
    }
    setSelectedPage(null)
    setDetailLoading(true)
    void fetchPolicyPage(pageId)
      .then((page) => {
        if (controller.signal.aborted) return
        setSelectedPage(page)
      })
      .catch((cause) => {
        if (controller.signal.aborted) return
        setError((cause as ApiError).message ?? 'This policy page could not be loaded.')
      })
      .finally(() => {
        if (!controller.signal.aborted) setDetailLoading(false)
      })
    return () => controller.abort()
  }, [pageId])

  const normalizedSearch = search.trim().toLowerCase()
  const searchResults = useMemo(() => {
    if (!normalizedSearch) return []
    return pages.filter((page) => [page.title, page.category, page.subcategory].filter(Boolean).some((value) => String(value).toLowerCase().includes(normalizedSearch))).slice(0, 30)
  }, [normalizedSearch, pages])
  const categoryPages = useMemo(() => pages.filter((page) => !category || page.category === category), [category, pages])
  const categoryCounts = useMemo(() => pages.reduce<Record<string, number>>((result, page) => {
    if (page.category) result[page.category] = (result[page.category] ?? 0) + 1
    return result
  }, {}), [pages])

  const choosePage = (page: PolicyPage) => {
    setGraphDetailOrigin(null)
    updateQuery({ category: (page.category ?? category) || null, pageId: page.id })
  }
  const chooseGraphPage = (
    selectedPageId: string | null,
    origin?: PolicyDocumentOrigin,
  ) => {
    if (!selectedPageId) {
      setGraphDetailOrigin(null)
      updateQuery({ category: null, pageId: null })
      return
    }
    const page = pages.find((candidate) => candidate.id === selectedPageId)
    setGraphDetailOrigin(origin ?? null)
    updateQuery({ category: (page?.category ?? category) || null, pageId: selectedPageId })
  }
  const switchView = (nextView: PolicyViewMode) => {
    setGraphDetailOrigin(null)
    updateQuery({
      view: nextView,
      category: null,
      pageId: null,
    })
  }

  return (
    <div className="policy-navigator-page">
      <header className="workspace-page-header policy-page-header">
        <div className="policy-page-tools">
          <div className="policy-search-wrap">
            <label><span className="sr-only">{t('policy.searchLabel')}</span><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder={t('policy.searchPlaceholder')} /></label>
            {normalizedSearch ? (
              <div className="policy-search-results" role="listbox" aria-label={t('policy.searchResults')}>
                {searchResults.map((page) => <button type="button" role="option" key={page.id} onClick={() => { choosePage(page); setSearch('') }}><strong>{page.title}</strong><span>{categoryLabel(page.category)}{page.subcategory ? ` › ${page.subcategory}` : ''}</span></button>)}
                {!searchResults.length && !isPolicyListPending ? <div><strong>No matching policy pages</strong><p>Try a broader phrase, or ask the AI assistant to help identify the topic.</p></div> : null}
              </div>
            ) : null}
          </div>
          <div className="segmented-actions" aria-label={t('nav.policy')}>
            <button type="button" aria-pressed={view === 'graph'} data-active={view === 'graph'} onClick={() => switchView('graph')}>{t('policy.graph')}</button>
            <button type="button" aria-pressed={view === 'hierarchy'} data-active={view === 'hierarchy'} onClick={() => switchView('hierarchy')}>{t('policy.hierarchy')}</button>
          </div>
        </div>
      </header>
      <main className={`policy-navigator-content policy-navigator-content--${view}${isNavigatorHome ? ' policy-navigator-content--home' : ''}`}>
        {error || graphError || listError ? <div className="page-error"><strong>Policy content could not be fully loaded</strong><p>{error ?? graphError ?? listError}</p><button type="button" className="secondary-action" onClick={() => void loadPolicies()}>Try again</button></div> : null}
        {view === 'graph' ? (
          <>
            <div className="policy-home-view policy-home-view--graph">
              {!graph ? <ContentSkeleton variant="graph" label={isGraphLoading ? 'Loading policy graph' : 'Policy graph unavailable'} /> : null}
              {graph
                ? (
                  <Suspense fallback={<div className="policy-loading" aria-live="polite">Preparing interactive graph…</div>}>
                    <PolicyGraphCanvas graph={graph} getCategoryLabel={categoryLabel} onSelectPage={chooseGraphPage} />
                  </Suspense>
                )
                : <div className="policy-loading" aria-live="polite">Loading policy graph…</div>}
            </div>
            {pageId ? (
              <PolicyDocumentContent
                key={pageId}
                isLoading={detailLoading}
                page={selectedPage}
                variant="drawer"
                origin={graphDetailOrigin}
                onClose={() => {
                  setGraphDetailOrigin(null)
                  updateQuery({ category: null, pageId: null })
                }}
              />
            ) : null}
          </>
        ) : isNavigatorHome ? (
          <div className="policy-home-view policy-home-view--hierarchy">
            <aside className="policy-hierarchy-key" aria-label="Policy hierarchy explanation">
              <span><strong>Policy area</strong> groups guidance by subject</span>
              <i aria-hidden="true">→</i>
              <span><strong>GOV.UK guidance page</strong> is the source document you can open and review</span>
            </aside>
            {isPolicyListPending && !pages.length ? <ContentSkeleton variant="card-grid" label="Loading policy categories" /> : <section className="policy-category-grid">
              {POLICY_CATEGORIES.map((item) => (
                <button type="button" key={item.slug} onClick={() => updateQuery({ category: item.slug })}>
                  <span className="policy-category-count">
                    <b>{categoryCounts[item.slug] ?? 0}</b>
                    <small>guidance pages</small>
                  </span>
                  <strong className="policy-category-title">{item.label}</strong>
                  <p>{item.copy}</p>
                  <em aria-hidden="true">
                    <svg viewBox="0 0 20 20">
                      <path d="M4 10h11M11 5l5 5-5 5" />
                    </svg>
                  </em>
                </button>
              ))}
            </section>}
          </div>
        ) : (
          <div className="policy-hierarchy-detail">
            <nav className="policy-breadcrumbs" aria-label="Policy path"><button type="button" onClick={() => updateQuery({ category: null, pageId: null })}>All policies</button>{category ? <><span>›</span><button type="button" onClick={() => updateQuery({ pageId: null })}>{categoryLabel(category)}</button></> : null}{selectedPage ? <><span>›</span><strong>{selectedPage.title}</strong></> : null}</nav>
            <div className="policy-detail-layout">
              <aside className="policy-tree-panel">
                <header><span className="page-kicker">Policy area</span><h2>{categoryLabel(category)}</h2><p>{categoryPages.length} GOV.UK guidance pages</p></header>
                <div className="policy-tree-list">{categoryPages.map((page) => <button type="button" key={page.id} data-active={page.id === pageId} onClick={() => choosePage(page)}><strong>{page.title}</strong></button>)}</div>
                {isPolicyListPending && !categoryPages.length ? <ContentSkeleton variant="list" label="Loading policy pages" /> : null}
                {!categoryPages.length && !isPolicyListPending ? <div className="list-empty">No pages are currently available in this category.</div> : null}
              </aside>
              <PolicyDocumentContent
                isLoading={detailLoading}
                page={selectedPage}
                variant="page"
              />
            </div>
          </div>
        )}
      </main>
    </div>
  )
}
