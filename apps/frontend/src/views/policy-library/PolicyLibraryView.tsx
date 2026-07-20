import { useCallback, useEffect, useMemo, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { getPolicyGraph, getPolicyPage, getPolicyPageRelations, listPolicyPages, type ApiError } from '../../api'
import { useApplicationStore } from '../../store/useApplicationStore'
import { useChatStore } from '../../store/useChatStore'
import type { PolicyGraph, PolicyPage, PolicyPageRelations } from '../../types/api'

type PolicyViewMode = 'hierarchy' | 'relations'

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

export function PolicyLibraryView() {
  const [searchParams, setSearchParams] = useSearchParams()
  const navigate = useNavigate()
  const setChatInput = useChatStore((state) => state.setInput)
  const application = useApplicationStore((state) => state.application)
  const [pages, setPages] = useState<PolicyPage[]>([])
  const [selectedPage, setSelectedPage] = useState<PolicyPage | null>(null)
  const [relations, setRelations] = useState<PolicyPageRelations | null>(null)
  const [graph, setGraph] = useState<PolicyGraph | null>(null)
  const [search, setSearch] = useState('')
  const [isLoading, setIsLoading] = useState(true)
  const [detailLoading, setDetailLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const category = searchParams.get('category') ?? ''
  const pageId = searchParams.get('pageId') ?? ''
  const view: PolicyViewMode = searchParams.get('view') === 'relations' ? 'relations' : 'hierarchy'

  const updateQuery = useCallback((next: { category?: string | null; pageId?: string | null; view?: PolicyViewMode }) => {
    const params = new URLSearchParams(searchParams)
    Object.entries(next).forEach(([key, value]) => value ? params.set(key, value) : params.delete(key))
    setSearchParams(params)
  }, [searchParams, setSearchParams])

  const loadPolicies = useCallback(async (signal?: AbortSignal) => {
    setIsLoading(true)
    setError(null)
    try {
      const [pageList, graphData] = await Promise.all([
        listPolicyPages({ limit: 500, offset: 0, signal }),
        getPolicyGraph(signal),
      ])
      setPages(pageList.items)
      setGraph(graphData)
    } catch (cause) {
      setError((cause as ApiError).message ?? 'Policy pages are temporarily unavailable.')
    } finally {
      setIsLoading(false)
    }
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    void loadPolicies(controller.signal)
    return () => controller.abort()
  }, [loadPolicies])

  useEffect(() => {
    const controller = new AbortController()
    if (!pageId) {
      setSelectedPage(null)
      setRelations(null)
      return () => controller.abort()
    }
    setDetailLoading(true)
    void Promise.all([getPolicyPage(pageId, controller.signal), getPolicyPageRelations(pageId, controller.signal)])
      .then(([page, relationData]) => { setSelectedPage(page); setRelations(relationData) })
      .catch((cause) => setError((cause as ApiError).message ?? 'This policy page could not be loaded.'))
      .finally(() => setDetailLoading(false))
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

  const askAboutPage = (mode: 'ask' | 'compare') => {
    if (!selectedPage) return
    const prefix = mode === 'compare'
      ? `Compare this GOV.UK policy with my current application and explain any suggested changes: ${selectedPage.title}`
      : `Explain this GOV.UK policy and how it may apply to my situation: ${selectedPage.title}`
    setChatInput(`${prefix}\n${selectedPage.url}`)
    void navigate('/workspace/assistant')
  }

  const choosePage = (page: PolicyPage) => updateQuery({ category: (page.category ?? category) || null, pageId: page.id })

  return (
    <div className="policy-navigator-page">
      <header className="workspace-page-header policy-page-header">
        <div><span className="page-kicker">GOV.UK structure</span><h1>Policy navigator</h1><p>Browse immigration policy by GOV.UK page relationships. This is a navigation view, not a legal decision.</p></div>
        <div className="policy-search-wrap">
          <label><span className="sr-only">Search immigration policy</span><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search policy titles and categories" /></label>
          {normalizedSearch ? (
            <div className="policy-search-results" role="listbox" aria-label="Policy search results">
              {searchResults.map((page) => <button type="button" role="option" key={page.id} onClick={() => { choosePage(page); setSearch('') }}><strong>{page.title}</strong><span>{categoryLabel(page.category)}{page.subcategory ? ` › ${page.subcategory}` : ''}</span></button>)}
              {!searchResults.length && !isLoading ? <div><strong>No matching policy pages</strong><p>Try a broader phrase, or ask the AI assistant to help identify the topic.</p></div> : null}
            </div>
          ) : null}
        </div>
      </header>
      <main className="policy-navigator-content">
        {error ? <div className="page-error"><strong>Policy content could not be fully loaded</strong><p>{error}</p><button type="button" className="secondary-action" onClick={() => void loadPolicies()}>Try again</button></div> : null}
        {!category && !pageId ? (
          <>
            <section className="policy-home-heading"><div><span className="page-kicker">12 policy areas</span><h2>Choose where to start</h2><p>Open a category to follow its pages and child relationships.</p></div><div className="segmented-actions"><button type="button" data-active={view === 'hierarchy'} onClick={() => updateQuery({ view: 'hierarchy' })}>Hierarchy</button><button type="button" data-active={view === 'relations'} onClick={() => updateQuery({ view: 'relations' })}>Relations</button></div></section>
            {view === 'hierarchy' ? (
              <section className="policy-category-grid">
                {POLICY_CATEGORIES.map((item) => <button type="button" key={item.slug} onClick={() => updateQuery({ category: item.slug })}><span>{categoryCounts[item.slug] ?? 0} pages</span><strong>{item.label}</strong><p>{item.copy}</p><em aria-hidden="true">→</em></button>)}
              </section>
            ) : (
              <section className="policy-relation-overview" aria-label="Accessible policy relationship overview">
                <div className="relation-center"><strong>UK immigration policy</strong><span>12 top-level areas</span></div>
                <div className="relation-node-grid">{POLICY_CATEGORIES.map((item) => <button type="button" key={item.slug} onClick={() => updateQuery({ category: item.slug, view: 'hierarchy' })}><strong>{item.label}</strong><span>{categoryCounts[item.slug] ?? 0} linked pages</span></button>)}</div>
              </section>
            )}
          </>
        ) : (
          <>
            <nav className="policy-breadcrumbs" aria-label="Policy path"><button type="button" onClick={() => updateQuery({ category: null, pageId: null })}>All policies</button>{category ? <><span>›</span><button type="button" onClick={() => updateQuery({ pageId: null })}>{categoryLabel(category)}</button></> : null}{selectedPage ? <><span>›</span><strong>{selectedPage.title}</strong></> : null}</nav>
            <div className="policy-detail-layout">
              <aside className="policy-tree-panel">
                <header><span className="page-kicker">Current category</span><h2>{categoryLabel(category)}</h2><p>{categoryPages.length} policy pages</p></header>
                <div className="policy-tree-list">{categoryPages.map((page) => <button type="button" key={page.id} data-active={page.id === pageId} onClick={() => choosePage(page)}><span>{page.subcategory ?? page.pageType ?? 'Policy page'}</span><strong>{page.title}</strong></button>)}</div>
                {!categoryPages.length && !isLoading ? <div className="list-empty">No pages are currently available in this category.</div> : null}
              </aside>
              <article className="policy-content-panel">
                {detailLoading ? <div className="content-loading">Loading policy detail…</div> : selectedPage ? (
                  <>
                    <header><span className="page-kicker">GOV.UK policy page</span><h2>{selectedPage.title}</h2><p>{selectedPage.subcategory ?? categoryLabel(selectedPage.category)}</p></header>
                    <div className="policy-content-notice">This workspace shows the policy relationship and source metadata currently available. Open GOV.UK to read and verify the full current wording.</div>
                    <section><h3>Where this page sits</h3><p>{relations?.parent ? `This page is linked below “${relations.parent.title}”.` : 'No parent page is recorded for this policy page.'} It has {relations?.children.length ?? 0} direct child pages and {relations?.related.length ?? 0} related pages.</p></section>
                    <section><h3>Use this policy</h3><p>Ask the assistant for a sourced explanation, or compare the policy with your confirmed application. Any proposed application change will still require your approval.</p></section>
                    <div className="policy-primary-actions"><button type="button" className="primary-action" onClick={() => askAboutPage('ask')}>Ask AI about this</button><button type="button" className="secondary-action" onClick={() => askAboutPage('compare')} disabled={!application}>Compare with my application</button>{selectedPage.url ? <a className="secondary-action" href={selectedPage.url} target="_blank" rel="noreferrer">Open GOV.UK</a> : null}</div>
                    {!application ? <p className="action-help">Create “My application” before comparing policy with personal application data.</p> : null}
                  </>
                ) : <div className="large-empty"><strong>Select a policy page</strong><p>Choose a page from the category tree to see its parent, children and related guidance.</p></div>}
              </article>
              <aside className="policy-context-panel">
                <section><span>Parent page</span>{relations?.parent ? <button type="button" onClick={() => choosePage(relations.parent!)}>{relations.parent.title}</button> : <p>None recorded</p>}</section>
                <section><span>Child pages</span>{relations?.children.length ? relations.children.slice(0, 8).map((page) => <button type="button" key={page.id} onClick={() => choosePage(page)}>{page.title}</button>) : <p>No direct children</p>}</section>
                <section><span>Related pages</span>{relations?.related.length ? relations.related.slice(0, 8).map((page) => <button type="button" key={page.id} onClick={() => choosePage(page)}>{page.title}</button>) : <p>No related pages</p>}</section>
              </aside>
            </div>
          </>
        )}
        {isLoading ? <div className="policy-loading" aria-live="polite">Loading GOV.UK policy structure…</div> : null}
        {graph && view === 'relations' && category ? <p className="policy-graph-summary">Relationship data available: {graph.nodes.length} nodes and {graph.edges.length} links. The hierarchy list remains the accessible navigation control.</p> : null}
      </main>
    </div>
  )
}
