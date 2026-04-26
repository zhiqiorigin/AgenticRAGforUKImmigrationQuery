import { InsightPanel } from '../features/visa-assistant/components/InsightPanel'
import { Sidebar } from '../features/visa-assistant/components/Sidebar'
import {
  AssistantView,
  MaterialsView,
  OperationsView,
  OverviewView,
  PolicyLibraryView,
  ReviewView,
} from '../features/visa-assistant/components/WorkbenchViews'
import { SAMPLE_QUESTIONS } from '../features/visa-assistant/constants'
import { useVisaAssistantStore } from '../store/useVisaAssistantStore'

export function VisaAssistantRoute() {
  const assistant = useVisaAssistantStore()
  const workspaceTitle = {
    overview: 'Case overview',
    assistant: 'Policy assistant',
    materials: 'Material planner',
    policy: 'Policy library',
    review: 'Reliability review',
    operations: 'BFF operations',
  }[assistant.activeView]

  return (
    <main className="app-shell">
      <Sidebar
        activeView={assistant.activeView}
        mode={assistant.mode}
        onModeChange={assistant.setMode}
        onViewChange={assistant.setActiveView}
        metrics={assistant.metrics}
        context={assistant.conversationContext}
        onReset={assistant.resetConversation}
      />

      <section className="conversation-panel" aria-label="UK visa assistant">
        <nav className="workspace-topbar" aria-label="Workspace status">
          <span>{workspaceTitle}</span>
          <div>
            <strong>BFF</strong>
            <strong>Agentic RAG</strong>
            <strong>GOV.UK evidence</strong>
          </div>
        </nav>

        {assistant.activeView === 'overview' ? (
          <OverviewView
            latestResponse={assistant.latestResponse}
            metrics={assistant.metrics}
            messageCount={assistant.messages.length}
            onOpenAssistant={() => assistant.setActiveView('assistant')}
          />
        ) : null}

        {assistant.activeView === 'assistant' ? (
          <AssistantView
            questions={SAMPLE_QUESTIONS}
            messages={assistant.messages}
            isLoading={assistant.isLoading}
            error={assistant.error}
            question={assistant.question}
            onPick={assistant.setQuestion}
            onChange={assistant.setQuestion}
            onSubmit={() => void assistant.submitQuestion(assistant.question)}
          />
        ) : null}

        {assistant.activeView === 'materials' ? <MaterialsView /> : null}
        {assistant.activeView === 'policy' ? <PolicyLibraryView /> : null}
        {assistant.activeView === 'review' ? <ReviewView latestResponse={assistant.latestResponse} /> : null}
        {assistant.activeView === 'operations' ? <OperationsView metrics={assistant.metrics} /> : null}
      </section>

      <InsightPanel response={assistant.latestResponse} />
    </main>
  )
}
