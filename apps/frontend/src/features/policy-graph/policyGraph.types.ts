import type { MultiUndirectedGraph } from 'graphology'

export type PolicyGraphNodeKind = 'root' | 'category' | 'page'

export type PolicyGraphNodeAttributes = {
  label: string
  kind: PolicyGraphNodeKind
  x: number
  y: number
  size: number
  color: string
  baseColor: string
  hidden: boolean
  highlighted: boolean
  forceLabel: boolean
  fixed: boolean
  motionPhase?: number
  zIndex: number
  parentId?: string
  childCount: number
  depth: number
  category?: string | null
  url?: string
}

export type PolicyGraphEdgeAttributes = {
  relationshipType: 'contains' | 'related' | 'root'
  color: string
  baseColor: string
  size: number
  hidden: boolean
  zIndex: number
}

export type PolicyGraphology = MultiUndirectedGraph<
  PolicyGraphNodeAttributes,
  PolicyGraphEdgeAttributes
>

export type PolicyGraphSceneControls = {
  zoomIn: () => void
  zoomOut: () => void
  resetView: () => void
  toggleMotion: () => void
}
