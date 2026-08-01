import { SafeMarkdown } from '../markdown/SafeMarkdown'
import { markdownComponents } from './markdown/markdownComponents'
import { normalizeStreamingMarkdown } from './markdown/normalizeStreamingMarkdown'

export function ChatMarkdown({
  content,
  isStreaming = false,
}: {
  content: string
  isStreaming?: boolean
}) {
  return (
    <SafeMarkdown
      className="chat-markdown"
      components={markdownComponents}
      content={normalizeStreamingMarkdown(content, isStreaming)}
    />
  )
}
