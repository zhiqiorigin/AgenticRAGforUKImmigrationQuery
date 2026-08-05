import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { isWorkflowFieldComplete } from '../../features/application/types'
import type { CaseWorkflow } from '../../features/application/types'
import { useTranslation } from '../../i18n/useTranslation'
import { useApplicationStore } from '../../store/useApplicationStore'
import { useConversationStore } from '../../store/useConversationStore'
import { ContentSkeleton } from '../../components/feedback/ContentSkeleton'
import type { VisaCase } from '../../types/api'
import {
  AttentionPanel,
  NewApplicationCard,
  OverviewApplicationCard,
  OverviewHeader,
  ProgressPanel,
  RecentActivityPanel,
  UsagePanel,
} from './components'
import './OverviewView.css'

function applicationTitle(item: Pick<VisaCase, 'title' | 'route'>, locale: string) {
  if (item.title) return item.title
  const route = item.route ?? 'Visa'
  return locale === 'zh-CN' ? `${route}申请` : `${route} application`
}

function routeLabel(value: string | undefined, locale: string) {
  const route = (value ?? '').toLowerCase()
  if (locale === 'zh-CN') {
    if (route.includes('student')) return '学生签证'
    if (route.includes('skilled')) return '技术工人签证'
    if (route.includes('family')) return '家庭签证'
    if (route.includes('visitor') || route.includes('visit')) return '访问签证'
  }
  return value?.replace(/\b\w/g, (letter) => letter.toUpperCase()) || 'Visa application'
}

function stageLabel(value: string | undefined, locale: string) {
  const stage = value?.replaceAll('_', ' ') || 'preparing'
  if (locale !== 'zh-CN') return stage
  if (stage === 'preparing') return '准备中'
  if (stage === 'submitted') return '已提交'
  if (stage === 'decision') return '等待结果'
  return stage
}

const FIELD_LABELS_ZH: Record<string, string> = {
  visa_requirement: '需要哪种英国访问许可？',
  visit_purpose: '本次访问的主要目的是什么？',
  arrival_date: '计划抵达英国日期',
  departure_date: '计划离开英国日期',
  places_to_visit: '计划访问哪些地点？',
  accommodation: '计划在哪里住宿？',
  estimated_trip_cost: '预计旅行总费用',
  travelling_companions: '谁将与你同行？',
}

const TASK_LABELS_ZH: Record<string, string> = {
  'Confirm the visa route and application context': '确认签证类型与申请背景',
  'Complete the application information': '完善申请信息',
  'Prepare supporting materials': '准备支持材料',
  'Review the application draft': '检查申请草稿',
}

function attentionItemLabel(id: string | undefined, value: string, locale: string) {
  if (locale !== 'zh-CN') return value
  return (id ? FIELD_LABELS_ZH[id] : undefined) ?? TASK_LABELS_ZH[value] ?? value
}

function statsFor(workflow?: CaseWorkflow) {
  if (!workflow) return undefined
  const missing = workflow.fields.filter((field) => field.required && !isWorkflowFieldComplete(field)).length
  const progressSteps = workflow.flowProgress?.steps?.length
    ? workflow.flowProgress.steps
    : workflow.steps
  const steps = progressSteps.filter((step) => step.status === 'completed').length
  const stepTotal = progressSteps.length
  const evidence = workflow.materials.filter((material) => material.status === 'ready').length
  const pendingMaterials = workflow.materials.filter((material) => (
    material.status !== 'ready'
    && material.status !== 'not_applicable'
  )).length
  const requiredFields = workflow.fields.filter((field) => field.required).length
  const infoRatio = requiredFields ? 1 - missing / requiredFields : 1
  const readiness = Math.round((
    (stepTotal ? steps / stepTotal : 0)
    + (workflow.materials.length ? evidence / workflow.materials.length : 0)
    + infoRatio
  ) / 3 * 100)
  const blocked = progressSteps.filter((step) => step.status === 'blocked').length
  const pendingStep = progressSteps.some((step) => (
    step.status !== 'completed' && step.status !== 'not_applicable'
  )) ? 1 : 0
  return { missing, steps, stepTotal, evidence, pendingMaterials, blocked, pendingStep, readiness }
}

function formatDate(value: string, locale: string) {
  return new Intl.DateTimeFormat(locale === 'zh-CN' ? 'zh-CN' : undefined, {
    year: 'numeric',
    month: 'numeric',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(new Date(value))
}

function formatCompact(value: number, locale: string) {
  return new Intl.NumberFormat(locale === 'zh-CN' ? 'zh-CN' : undefined, {
    notation: 'compact',
    maximumFractionDigits: 1,
  }).format(value)
}

type UsagePeriod = '7d' | '30d' | 'all'

function usageSamplesForPeriod(
  events: Array<{ tokens: number; timestamp: number }>,
  period: UsagePeriod,
) {
  if (period === 'all') return events.slice(-12).map((event) => event.tokens)

  const days = period === '7d' ? 7 : 30
  const bucketCount = period === '7d' ? 7 : 10
  const bucketDuration = days / bucketCount * 24 * 60 * 60 * 1000
  const rangeStart = Date.now() - days * 24 * 60 * 60 * 1000
  const samples = Array.from({ length: bucketCount }, () => 0)

  events.forEach((event) => {
    if (event.timestamp < rangeStart) return
    const bucket = Math.min(Math.floor((event.timestamp - rangeStart) / bucketDuration), bucketCount - 1)
    samples[bucket] += event.tokens
  })

  return samples
}

export function OverviewView() {
  const navigate = useNavigate()
  const { locale, t } = useTranslation()
  const application = useApplicationStore((state) => state.application)
  const applications = useApplicationStore((state) => state.applications)
  const workflowCache = useApplicationStore((state) => state.workflowCache)
  const initializeApplication = useApplicationStore((state) => state.initializeApplication)
  const loadApplications = useApplicationStore((state) => state.loadApplications)
  const switchApplication = useApplicationStore((state) => state.switchApplication)
  const syncStatus = useApplicationStore((state) => state.syncStatus)
  const conversations = useConversationStore((state) => state.conversations)
  const [usagePeriod, setUsagePeriod] = useState<UsagePeriod>('7d')

  useEffect(() => {
    void initializeApplication()
    void loadApplications()
  }, [initializeApplication, loadApplications])

  const openApplication = () => void navigate('/workspace/application')
  const openSelectedApplication = async (caseId: string) => {
    await switchApplication(caseId)
    void navigate('/workspace/application')
  }

  if (!application && syncStatus === 'syncing') {
    return (
      <div className="overview-page overview-glass-page">
        <OverviewHeader
          title={t('overview.workspace.title')}
          applicationsLabel=""
          attentionLabel=""
          updatedLabel=""
          hasAttention={false}
        />
        <main className="overview-glass-content"><ContentSkeleton variant="card-grid" label="Loading workspace overview" /></main>
      </div>
    )
  }

  if (!application) {
    return (
      <div className="overview-page overview-glass-page">
        <OverviewHeader
          title={t('overview.workspace.title')}
          applicationsLabel={`0 ${t('overview.workspace.applications')}`}
          attentionLabel={`0 ${t('overview.workspace.needsAttention')}`}
          updatedLabel=""
          hasAttention={false}
        />
        <main className="overview-empty-content">
          <h2>{locale === 'zh-CN' ? '还没有申请' : 'No applications yet'}</h2>
          <p>{t('overview.workspace.summary')}</p>
          <button type="button" className="primary-action" onClick={openApplication}>{t('overview.workspace.newApplication')}</button>
        </main>
      </div>
    )
  }

  const currentStats = statsFor(application)!
  const missingField = application.fields.find((field) => field.required && !isWorkflowFieldComplete(field))
  const nextStep = application.steps.find((step) => step.status !== 'completed' && step.status !== 'not_applicable')
  const allApplications = applications.length
    ? applications
    : [{
        id: application.id,
        title: application.title,
        route: application.route,
        stage: application.stage,
        missingFacts: [],
        updatedAt: application.updatedAt,
        applicationVersion: application.version,
      } as unknown as VisaCase]
  const visibleApplications = allApplications.slice(0, 3)
  const attentionCount = allApplications.filter((item) => {
    const stats = item.id === application.id ? currentStats : statsFor(workflowCache[item.id])
    return stats
      ? stats.missing + stats.pendingMaterials + stats.pendingStep > 0
      : Boolean(item.missingFacts?.length)
  }).length
  const usageEvents = conversations
    .flatMap((conversation) => conversation.messages
      .filter((message) => message.response?.agentState.tokenUsage)
      .map((message) => ({
        tokens: message.response?.agentState.tokenUsage?.total_tokens
          ?? message.response?.agentState.tokenUsage?.totalTokens
          ?? 0,
        timestamp: new Date(message.createdAt ?? conversation.updatedAt).getTime(),
      })))
    .filter((event) => event.tokens > 0 && Number.isFinite(event.timestamp))
    .sort((a, b) => a.timestamp - b.timestamp)
  const usageSamples = usageSamplesForPeriod(usageEvents, usagePeriod)
  const recordedTokens = usageSamples.reduce((sum, value) => sum + value, 0)

  const estimateLabel = locale === 'zh-CN' ? '预计 5 分钟' : 'About 5 minutes'

  return (
    <div className="overview-page overview-glass-page">
      <OverviewHeader
        title={t('overview.workspace.title')}
        applicationsLabel={`${allApplications.length} ${t('overview.workspace.applications')}`}
        attentionLabel={`${attentionCount} ${t('overview.workspace.needsAttention')}`}
        updatedLabel={`${t('overview.workspace.lastUpdated')} ${formatDate(application.updatedAt, locale)}`}
        hasAttention={attentionCount > 0}
      />

      <main className="overview-glass-content">
        <section className="overview-applications-section">
          <div className="overview-section-heading">
            <h2>{t('overview.workspace.yourApplications')}</h2>
          </div>
          <div className="overview-glass-application-row">
            {visibleApplications.map((item) => {
              const stats = item.id === application.id ? currentStats : statsFor(workflowCache[item.id])
              const actionCount = stats
                ? stats.missing + stats.pendingMaterials + stats.pendingStep
                : item.missingFacts?.length ?? 0
              const actionLabel = actionCount
                ? `${actionCount} ${actionCount === 1 ? t('overview.workspace.actionSingular') : t('overview.workspace.actionPlural')}`
                : t('overview.workspace.noAction')
              return (
                <OverviewApplicationCard
                  key={item.id}
                  title={applicationTitle(item, locale)}
                  route={routeLabel(item.route, locale)}
                  stage={stageLabel(item.stage, locale)}
                  readiness={stats?.readiness}
                  readinessLabel={stats ? t('overview.workspace.prepared') : t('overview.workspace.openToView')}
                  actionLabel={actionLabel}
                  hasAction={actionCount > 0}
                  selected={item.id === application.id}
                  selectedLabel={t('overview.workspace.selected')}
                  routeKind={item.route?.toLowerCase().includes('student') ? 'student' : 'visitor'}
                  onSelect={() => void openSelectedApplication(item.id)}
                />
              )
            })}
            <NewApplicationCard label={t('overview.workspace.newApplication')} onClick={openApplication} />
          </div>
        </section>

        <section className="overview-glass-dashboard-grid">
          <AttentionPanel
            contextLabel={locale === 'zh-CN' ? '当前申请 · 下一步待办' : 'Current application · Next action'}
            itemTitle={attentionItemLabel(missingField?.id, missingField?.label ?? nextStep?.title ?? t('overview.workspace.noBlockers'), locale)}
            actionLabel={t('overview.workspace.handleNow')}
            estimateLabel={estimateLabel}
            onAction={openApplication}
          />
          <ProgressPanel
            key={`progress-${application.id}`}
            title={t('overview.workspace.currentProgress')}
            readiness={currentStats.readiness}
            readinessLabel={t('overview.workspace.prepared')}
            stepsLabel={t('overview.workspace.stepsCompleted')}
            stepsValue={`${currentStats.steps}/${currentStats.stepTotal}`}
            evidenceLabel={locale === 'zh-CN' ? '材料' : 'Evidence'}
            evidenceValue={`${currentStats.evidence}/${application.materials.length}`}
            missingLabel={locale === 'zh-CN' ? '缺失信息' : 'Missing info'}
            missingValue={currentStats.missing}
            onOpen={openApplication}
          />
          <UsagePanel
            key={`usage-${application.id}-${usagePeriod}`}
            title={t('overview.workspace.aiUsage')}
            period={usagePeriod}
            periodAriaLabel={t('overview.workspace.usagePeriod')}
            periodOptions={[
              { value: '7d', label: t('overview.workspace.usageLast7Days') },
              { value: '30d', label: t('overview.workspace.usageLast30Days') },
              { value: 'all', label: t('overview.workspace.usageAllTime') },
            ]}
            tokenLabel={recordedTokens ? t('overview.workspace.recordedTokens') : t('overview.workspace.noRecordedTokens')}
            value={recordedTokens ? formatCompact(recordedTokens, locale) : '—'}
            samples={usageSamples}
            onPeriodChange={setUsagePeriod}
          />
        </section>

        <RecentActivityPanel
          title={locale === 'zh-CN' ? '最近活动' : 'Recent activity'}
          actionLabel={locale === 'zh-CN' ? '查看申请' : 'View application'}
          activities={application.activities.slice(0, 4)}
          formatDate={(value) => formatDate(value, locale)}
          onOpen={openApplication}
        />
      </main>
    </div>
  )
}
