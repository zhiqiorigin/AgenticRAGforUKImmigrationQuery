import { useCallback, useEffect, useMemo, useState } from 'react'
import { getBffMetrics, queryVisaAssistant } from '../api/visaAssistantApi'
import type { ChatMode, ConversationContext, Message, MetricsSnapshot, WorkspaceView } from '../types/api'

export function useVisaAssistantStore() {
  const [activeView, setActiveView] = useState<WorkspaceView>('overview')
  const [mode, setMode] = useState<ChatMode>('agentic')
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState<Message[]>([])
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [metrics, setMetrics] = useState<MetricsSnapshot | null>(null)
  const [conversationContext, setConversationContext] = useState<ConversationContext>({
    knownFacts: {},
  })

  const latestResponse = useMemo(
    () => [...messages].reverse().find((message) => message.response)?.response,
    [messages],
  )

  const refreshMetrics = useCallback(async () => {
    try {
      setMetrics(await getBffMetrics())
    } catch {
      setMetrics(null)
    }
  }, [])

  useEffect(() => {
    void refreshMetrics()
  }, [refreshMetrics])

  const submitQuestion = useCallback(
    async (rawQuestion: string) => {
      const trimmed = rawQuestion.trim()
      if (!trimmed || isLoading) return

      setError(null)
      setQuestion('')
      setIsLoading(true)

      setMessages((current) => [
        ...current,
        {
          id: crypto.randomUUID(),
          role: 'user',
          text: trimmed,
        },
      ])

      try {
        const response = await queryVisaAssistant({
          mode,
          question: trimmed,
          context: conversationContext,
        })

        setMessages((current) => [
          ...current,
          {
            id: crypto.randomUUID(),
            role: 'assistant',
            text: response.answer,
            response,
          },
        ])

        if (mode === 'agentic') {
          setConversationContext({
            category: response.agentState.selectedCategories[0],
            priorIntent: response.agentState.intent ?? undefined,
            knownFacts: response.agentState.extractedFacts ?? {},
            conversationId: response.conversationId ?? undefined,
          })
        }
      } catch (cause) {
        setError(cause instanceof Error ? cause.message : 'Request failed')
      } finally {
        setIsLoading(false)
        void refreshMetrics()
      }
    },
    [conversationContext, isLoading, mode, refreshMetrics],
  )

  const resetConversation = useCallback(() => {
    setMessages([])
    setConversationContext({ knownFacts: {} })
    setError(null)
  }, [])

  return {
    activeView,
    setActiveView,
    mode,
    setMode,
    question,
    setQuestion,
    messages,
    isLoading,
    error,
    metrics,
    conversationContext,
    latestResponse,
    submitQuestion,
    resetConversation,
  }
}
