export function normalizeStreamingMarkdown(content: string, isStreaming: boolean) {
  if (!isStreaming) return content

  const fenceMatches = content.match(/```/g)
  if (fenceMatches && fenceMatches.length % 2 === 1) {
    return `${content}\n\`\`\``
  }

  return content
}
