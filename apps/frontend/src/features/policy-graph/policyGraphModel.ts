import { MultiUndirectedGraph } from 'graphology'
import type { PolicyGraph } from '../../types/api'
import type {
  PolicyGraphEdgeAttributes,
  PolicyGraphNodeAttributes,
  PolicyGraphology,
} from './policyGraph.types'

export const POLICY_GRAPH_ROOT_ID = 'policy-graph:root'

const ROOT_COLOR = '#075bbb'
const CATEGORY_COLOR = '#3b86dc'
const PAGE_COLOR = '#a9cdf5'
const CONTAINS_EDGE_COLOR = '#aec7e3'
const RELATED_EDGE_COLOR = '#b8add8'

function stableUnit(value: string, salt: number) {
  let hash = 2166136261 + salt
  for (let index = 0; index < value.length; index += 1) {
    hash ^= value.charCodeAt(index)
    hash = Math.imul(hash, 16777619)
  }
  return (hash >>> 0) / 4294967295
}

function nodeAttributes(
  node: PolicyGraph['nodes'][number],
  parentId: string | undefined,
  categoryIndex: number,
  pageIndex: number,
  parentPosition?: { x: number; y: number },
): PolicyGraphNodeAttributes {
  const isCategory = node.type === 'category'
  const categoryAngle = categoryIndex * Math.PI * 2
  const pageAngle = categoryAngle + (stableUnit(node.id, 17) - 0.5) * 1.2
  const isNestedPage = !isCategory && node.depth > 2 && parentPosition
  const pageRadius = isNestedPage
    ? 4.2 + (pageIndex % 4) * 1.1 + stableUnit(node.id, 43)
    : 7 + (pageIndex % 5) * 1.8 + stableUnit(node.id, 43) * 2
  const x = isCategory
    ? Math.cos(categoryAngle) * 14
    : (parentPosition?.x ?? Math.cos(categoryAngle) * 14) + Math.cos(pageAngle) * pageRadius
  const y = isCategory
    ? Math.sin(categoryAngle) * 14
    : (parentPosition?.y ?? Math.sin(categoryAngle) * 14) + Math.sin(pageAngle) * pageRadius
  const color = isCategory ? CATEGORY_COLOR : PAGE_COLOR
  const isBranch = !isCategory && node.childCount > 0

  return {
    label: node.label,
    kind: node.type,
    x,
    y,
    size: isCategory ? 8 : isBranch ? 6.4 : 4.8,
    color,
    baseColor: color,
    hidden: false,
    highlighted: false,
    forceLabel: isCategory || isBranch,
    fixed: false,
    motionPhase: isCategory ? stableUnit(node.id, 91) * Math.PI * 2 : undefined,
    zIndex: isCategory ? 3 : isBranch ? 2 : 1,
    parentId,
    childCount: node.childCount,
    depth: node.depth,
    category: node.category,
    url: node.url,
  }
}

function edgeAttributes(
  relationshipType: PolicyGraphEdgeAttributes['relationshipType'],
): PolicyGraphEdgeAttributes {
  const isRelated = relationshipType === 'related'
  const isRoot = relationshipType === 'root'
  const color = isRelated ? RELATED_EDGE_COLOR : CONTAINS_EDGE_COLOR

  return {
    relationshipType,
    color,
    baseColor: color,
    size: isRoot ? 1.35 : isRelated ? 0.65 : 0.85,
    hidden: false,
    zIndex: isRoot ? 2 : 1,
  }
}

export function createPolicyGraphology(
  input: PolicyGraph,
  getCategoryLabel: (slug?: string | null) => string,
): PolicyGraphology {
  const graph = new MultiUndirectedGraph<
    PolicyGraphNodeAttributes,
    PolicyGraphEdgeAttributes
  >()
  const categoryNodes = input.nodes.filter((node) => node.type === 'category')
  const categoryIndexById = new Map(
    categoryNodes.map((node, index) => [node.id, index / Math.max(categoryNodes.length, 1)]),
  )
  const parentIdByNodeId = new Map<string, string>()
  const pageIndexByParent = new Map<string, number>()

  input.edges.forEach((edge) => {
    if (edge.relationshipType === 'contains') {
      parentIdByNodeId.set(edge.target, edge.source)
    }
  })
  input.nodes.forEach((node) => {
    if (node.parentId) parentIdByNodeId.set(node.id, node.parentId)
  })

  graph.addNode(POLICY_GRAPH_ROOT_ID, {
    label: 'UK immigration policy',
    kind: 'root',
    x: 0,
    y: 0,
    size: 13,
    color: ROOT_COLOR,
    baseColor: ROOT_COLOR,
    hidden: false,
    highlighted: true,
    forceLabel: true,
    fixed: true,
    motionPhase: 0,
      zIndex: 4,
      childCount: categoryNodes.length,
      depth: 0,
  })

  categoryNodes.forEach((node) => {
    const angleIndex = categoryIndexById.get(node.id) ?? 0
    graph.addNode(node.id, {
      ...nodeAttributes(
        { ...node, label: getCategoryLabel(node.category ?? node.label.replace(/^category:/, '')) },
        POLICY_GRAPH_ROOT_ID,
        angleIndex,
        0,
      ),
      parentId: POLICY_GRAPH_ROOT_ID,
    })
    graph.addUndirectedEdgeWithKey(
      `${POLICY_GRAPH_ROOT_ID}:${node.id}`,
      POLICY_GRAPH_ROOT_ID,
      node.id,
      edgeAttributes('root'),
    )
  })

  input.nodes
    .filter((node) => node.type === 'page')
    .sort((left, right) => left.depth - right.depth || left.label.localeCompare(right.label))
    .forEach((node) => {
      const parentId = parentIdByNodeId.get(node.id)
      const categoryId = `category:${node.category ?? 'uncategorised'}`
      const parentIndex = categoryIndexById.get(categoryId) ?? stableUnit(node.id, 7)
      const pageIndex = parentId ? pageIndexByParent.get(parentId) ?? 0 : 0
      if (parentId) pageIndexByParent.set(parentId, pageIndex + 1)
      const parentPosition = parentId && graph.hasNode(parentId)
        ? {
            x: graph.getNodeAttribute(parentId, 'x'),
            y: graph.getNodeAttribute(parentId, 'y'),
          }
        : undefined
      graph.addNode(node.id, nodeAttributes(
        node,
        parentId,
        parentIndex,
        pageIndex,
        parentPosition,
      ))
    })

  input.edges.forEach((edge) => {
    if (!graph.hasNode(edge.source) || !graph.hasNode(edge.target)) return
    graph.addUndirectedEdgeWithKey(
      edge.id,
      edge.source,
      edge.target,
      edgeAttributes(edge.relationshipType),
    )
  })

  return graph
}
