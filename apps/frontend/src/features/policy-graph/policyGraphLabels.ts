import type {
  NodeHoverDrawingFunction,
  NodeLabelDrawingFunction,
} from 'sigma/rendering'
import type {
  PolicyGraphEdgeAttributes,
  PolicyGraphNodeAttributes,
} from './policyGraph.types'

type GraphNodeLabelDrawer = NodeLabelDrawingFunction<
  PolicyGraphNodeAttributes,
  PolicyGraphEdgeAttributes
>

type GraphNodeHoverDrawer = NodeHoverDrawingFunction<
  PolicyGraphNodeAttributes,
  PolicyGraphEdgeAttributes
>

function fitText(context: CanvasRenderingContext2D, text: string, maxWidth: number) {
  if (context.measureText(text).width <= maxWidth) return text
  let low = 0
  let high = text.length
  while (low < high) {
    const middle = Math.ceil((low + high) / 2)
    if (context.measureText(`${text.slice(0, middle)}…`).width <= maxWidth) low = middle
    else high = middle - 1
  }
  return `${text.slice(0, low).trimEnd()}…`
}

function labelLines(
  context: CanvasRenderingContext2D,
  label: string,
  maxWidth: number,
) {
  const words = label.trim().split(/\s+/)
  if (words.length === 1) return [fitText(context, words[0], maxWidth)]

  let firstLine = words[0]
  let splitIndex = 1
  while (
    splitIndex < words.length
    && context.measureText(`${firstLine} ${words[splitIndex]}`).width <= maxWidth
  ) {
    firstLine += ` ${words[splitIndex]}`
    splitIndex += 1
  }

  if (splitIndex === words.length) return [firstLine]
  return [firstLine, fitText(context, words.slice(splitIndex).join(' '), maxWidth)]
}

export const drawPolicyGraphNodeLabel: GraphNodeLabelDrawer = (context, data, settings) => {
  if (!data.label) return

  const kind = data.kind as PolicyGraphNodeAttributes['kind'] | undefined
  const fontSize = kind === 'root' ? 14 : kind === 'category' ? 12 : 11
  const maxWidth = kind === 'root' ? 176 : kind === 'category' ? 142 : 154
  const lineHeight = fontSize + 3
  const labelColor = settings.labelColor.attribute
    ? String(data[settings.labelColor.attribute] ?? settings.labelColor.color ?? '#17365d')
    : settings.labelColor.color ?? '#17365d'

  context.save()
  context.fillStyle = labelColor
  context.font = `${settings.labelWeight} ${fontSize}px ${settings.labelFont}`
  context.textAlign = 'center'
  context.textBaseline = 'top'

  const lines = labelLines(context, data.label, maxWidth)
  const stableNodeRadius = kind === 'root' ? 13 : kind === 'category' ? 8 : 5.4
  const startY = data.y + stableNodeRadius + 6
  lines.forEach((line, index) => {
    context.fillText(line, data.x, startY + index * lineHeight)
  })
  context.restore()
}

export const drawPolicyGraphNodeHover: GraphNodeHoverDrawer = (context, data, settings) => {
  context.save()
  context.beginPath()
  context.arc(data.x, data.y, data.size + 5, 0, Math.PI * 2)
  context.fillStyle = 'rgba(30, 126, 218, 0.12)'
  context.fill()
  context.strokeStyle = 'rgba(17, 105, 194, 0.38)'
  context.lineWidth = 1.5
  context.stroke()
  context.restore()
  drawPolicyGraphNodeLabel(context, data, settings)
}
