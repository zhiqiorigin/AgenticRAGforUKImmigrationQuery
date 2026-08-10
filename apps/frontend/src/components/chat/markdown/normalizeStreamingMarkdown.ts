// ── Pipeline: each handler takes incomplete markdown and returns repaired markdown ──

type RepairFn = (input: string) => string

function pipe(input: string, ...fns: RepairFn[]): string {
  return fns.reduce((result, fn) => fn(result), input)
}

// ─── Individual repair functions ──────────────────────────────────────────────

/** Close unclosed fenced code blocks: ``` → ``` */
function closeCodeFences(input: string): string {
  const count = (input.match(/```/g) ?? []).length
  return count % 2 === 1 ? `${input}\n\`\`\`` : input
}

/** Close unclosed inline code spans: single / double backtick pairs */
function closeInlineCode(input: string): string {
  const fenceBackticks = (input.match(/```/g) ?? []).length * 3
  const totalBackticks = (input.match(/`/g) ?? []).length
  const inlineBackticks = totalBackticks - fenceBackticks
  if (inlineBackticks <= 0) return input

  // Group consecutive backtick runs to match opener/closer lengths
  const runs = [...input.matchAll(/`+/g)]
    .filter((m) => m[0].length !== 3) // skip fences
    .map((m) => m[0].length)

  const stack: number[] = []
  for (const len of runs) {
    const top = stack[stack.length - 1]
    if (top === len) {
      stack.pop() // matched closer
    } else {
      stack.push(len) // unmatched opener
    }
  }

  return stack.length > 0 ? `${input}${'`'.repeat(stack[stack.length - 1])} ` : input
}

/** Close unclosed bold: ** or __ */
function closeBold(input: string): string {
  let result = input
  result = closePairs(result, /\*\*/g, '**')
  result = closePairs(result, /__/g, '__')
  return result
}

/** Close unclosed italic: single * (not part of **), single _ (not part of __) */
function closeItalic(input: string): string {
  let result = input
  // Single * that is NOT part of ** (use negative lookbehind/ahead)
  result = closeSingleAsterisk(result)
  // Single _ that is NOT part of __
  result = closePairs(result, /(?<!_)_(?!_)/g, '_')
  return result
}

/** Close unclosed strikethrough: ~~ */
function closeStrikethrough(input: string): string {
  return closePairs(input, /~~/g, '~~')
}

/** Close unclosed link brackets: [text] without matching ] or (url) without ) */
function closeLinks(input: string): string {
  let result = input

  // Count [ and ] — close unclosed [
  const openBrackets = (result.match(/(?<!\\)\[/g) ?? []).length
  const closeBrackets = (result.match(/(?<!\\)\]/g) ?? []).length
  if (openBrackets > closeBrackets) {
    // Has unclosed [ — close it and any unclosed ( after it
    const afterLastOpen = result.lastIndexOf('[')
    const afterLastClose = result.lastIndexOf(']')
    if (afterLastOpen > afterLastClose) {
      // Check if there's a ( after the last [ without a matching )
      const linkStart = result.indexOf('](', afterLastOpen)
      const afterLink = linkStart >= 0 ? result.slice(linkStart + 2) : ''
      const openParens = (afterLink.match(/(?<!\\)\(/g) ?? []).length
      const closeParens = (afterLink.match(/(?<!\\)\)/g) ?? []).length
      if (linkStart >= 0 && openParens > closeParens) {
        result = `${result})`
      } else if (openBrackets > closeBrackets) {
        result = `${result}]`
      }
    }
  }

  return result
}

/** Close unbalanced HTML tags (very best-effort, only handles simple <tag>...</tag>) */
function closeHtmlTags(input: string): string {
  const openTags = [...input.matchAll(/<(\w+)[^>]*>/g)]
  const closeTags = [...input.matchAll(/<\/(\w+)>/g)]

  const stack: string[] = []
  for (const m of openTags) {
    stack.push(m[1])
  }
  for (const m of closeTags) {
    const tag = m[1]
    const idx = stack.lastIndexOf(tag)
    if (idx >= 0) {
      stack.splice(idx, 1)
    }
  }

  // Append closing tags in reverse order
  return stack.length > 0
    ? `${input}${stack.reverse().map((t) => `</${t}>`).join('')}`
    : input
}

// ─── Helpers ───────────────────────────────────────────────────────────────────

function closePairs(input: string, regex: RegExp, marker: string): string {
  const matches = input.match(regex)
  if (matches && matches.length % 2 === 1) {
    return `${input}${marker}`
  }
  return input
}

function closeSingleAsterisk(input: string): string {
  // Match * that is NOT part of ** — use index-based approach to avoid regex complexity
  const chars = [...input]
  let open = false
  for (let i = 0; i < chars.length; i++) {
    if (chars[i] === '*') {
      // Check if this is part of **
      if (chars[i + 1] === '*') {
        i++ // skip the second *
        continue
      }
      open = !open
    }
  }
  return open ? `${input}*` : input
}

// ─── Public API ────────────────────────────────────────────────────────────────

/**
 * Repair incomplete streaming markdown by closing unclosed constructs.
 * Each handler is a pure function: input → output.
 *
 * Architecture mirrors streamdown's `remend()` pipeline:
 *   pipe(input, closeCodeFences, closeInlineCode, closeBold, ...)
 */
export function remendMarkdown(content: string): string {
  return pipe(
    content,
    closeCodeFences,
    closeInlineCode,
    closeBold,
    closeItalic,
    closeStrikethrough,
    closeLinks,
    closeHtmlTags,
  )
}

/**
 * Applies markdown repair when streaming or cancelled (incomplete content).
 * When isStreaming is false (normal completed message), returns content as-is.
 */
export function normalizeStreamingMarkdown(content: string, isStreaming: boolean): string {
  if (!isStreaming) return content
  return remendMarkdown(content)
}
