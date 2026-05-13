import { useEffect } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { ChatWindow } from '../../components/chat'
import { useTranslation } from '../../i18n/useTranslation'
import { useChatStore } from '../../store/useChatStore'
import { selectCurrentConversation, useConversationStore } from '../../store/useConversationStore'
import { QuestionSuggestions } from './components/QuestionSuggestions'

export function AssistantView() {
  const { conversationId } = useParams()
  const navigate = useNavigate()
  const { locale, t, toggleLocale } = useTranslation()
  const conversation = useConversationStore(selectCurrentConversation)
  const currentConversationId = useConversationStore((state) => state.currentConversationId)
  const setCurrentConversationId = useConversationStore((state) => state.setCurrentConversationId)
  const createConversation = useConversationStore((state) => state.createConversation)
  const conversations = useConversationStore((state) => state.conversations)
  const input = useChatStore((state) => state.input)
  const mode = useChatStore((state) => state.mode)
  const setMode = useChatStore((state) => state.setMode)
  const setInput = useChatStore((state) => state.setInput)
  const isStreaming = useChatStore((state) => state.isStreaming)
  const error = useChatStore((state) => state.error)
  const submitQuestion = useChatStore((state) => state.submitQuestion)
  const stopStreaming = useChatStore((state) => state.stopStreaming)

  useEffect(() => {
    if (conversationId) {
      const exists = conversations.some((item) => item.id === conversationId)
      if (exists && currentConversationId !== conversationId) {
        setCurrentConversationId(conversationId)
      }
      return
    }

    if (!currentConversationId) {
      const next = createConversation()
      void navigate(`/conversations/${next.id}`, { replace: true })
    }
  }, [conversationId, conversations, createConversation, currentConversationId, navigate, setCurrentConversationId])

  return (
    <div className="assistant-view">
      <header className="assistant-page-header">
        <div>
          <h1>Assistant</h1>
          <p>{t('assistant.copy')}</p>
        </div>
        <div className="assistant-header-actions">
          <button className="select-button" type="button" onClick={toggleLocale}>
            {locale === 'en' ? 'English' : 'Chinese'}
          </button>
          <select
            className="select-button"
            aria-label={t('mode.title')}
            value={mode}
            onChange={(event) => setMode(event.target.value as typeof mode)}
          >
            <option value="agentic">Standard Mode</option>
            <option value="rag">Policy Search</option>
          </select>
        </div>
      </header>
      <ChatWindow
        messages={conversation?.messages ?? []}
        input={input}
        isStreaming={isStreaming}
        error={error}
        onInputChange={setInput}
        onStop={stopStreaming}
        emptyContent={
          <div className="assistant-welcome">
            <h2>How can I help with your UK visa case?</h2>
            <p>Ask anything about requirements, evidence, or policy.</p>
            <QuestionSuggestions onPick={setInput} />
          </div>
        }
        onSubmit={() => {
          if (!conversation) return
          void submitQuestion({
            conversationId: conversation.id,
            question: input,
            context: conversation.context,
          })
        }}
      />
    </div>
  )
}
