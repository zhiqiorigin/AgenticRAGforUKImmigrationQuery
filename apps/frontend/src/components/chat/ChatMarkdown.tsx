import ReactMarkdown from 'react-markdown'
import rehypeSanitize from 'rehype-sanitize'
import remarkGfm from 'remark-gfm'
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
    <div className="chat-markdown">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        rehypePlugins={[rehypeSanitize]}
        components={markdownComponents}
      >
        {normalizeStreamingMarkdown(content, isStreaming)}
      </ReactMarkdown>
    </div>
  )
}
