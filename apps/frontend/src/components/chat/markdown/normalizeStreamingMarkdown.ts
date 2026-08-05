export function normalizeStreamingMarkdown(content: string, isStreaming: boolean) {
  if (!isStreaming) return content

  let result = content

  // Close unclosed fenced code blocks: count ``` occurrences, close if odd
  const fenceOpenings = (result.match(/```/g) ?? []).length
  if (fenceOpenings % 2 === 1) {
    // Append a closing fence on a new line
    result = `${result}\n\`\`\``
  }

  // Close unclosed inline code: count single/double backticks (not fences)
  const totalBackticks = (result.match(/`/g) ?? []).length
  const inlineBackticks = totalBackticks - fenceOpenings * 3
  if (inlineBackticks % 2 === 1) {
    result = `${result}\` `
  }

  return result
}
