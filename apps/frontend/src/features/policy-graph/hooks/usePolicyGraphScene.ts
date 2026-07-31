import { useCallback, useEffect, useRef, useState, type RefObject } from 'react'
import forceAtlas2 from 'graphology-layout-forceatlas2'
import FA2Layout from 'graphology-layout-forceatlas2/worker'
import Sigma from 'sigma'
import {
  drawPolicyGraphNodeHover,
  drawPolicyGraphNodeLabel,
} from '../policyGraphLabels'
import { POLICY_GRAPH_ROOT_ID } from '../policyGraphModel'
import type {
  PolicyGraphEdgeAttributes,
  PolicyGraphNodeAttributes,
  PolicyGraphology,
  PolicyGraphSceneControls,
} from '../policyGraph.types'

type UsePolicyGraphSceneOptions = {
  containerRef: RefObject<HTMLDivElement | null>
  trailCanvasRef: RefObject<HTMLCanvasElement | null>
  graph: PolicyGraphology
  reducedMotion: boolean
  onSelectPage: (
    pageId: string | null,
    origin?: { x: number; y: number },
  ) => void
}

type PolicyGraphSceneState = PolicyGraphSceneControls & {
  activeLabel: string | null
  focusedLabel: string | null
  motionEnabled: boolean
  ready: boolean
  zoomPercent: number
}

const DIM_NODE_COLOR = '#c5d2e1'
const DIM_EDGE_COLOR = '#dbe4ee'
const ACTIVE_NODE_COLOR = '#0878d1'
const NEIGHBOR_NODE_COLOR = '#4a93e8'
const ACTIVE_EDGE_COLOR = '#1684db'

function neighborhood(
  graph: PolicyGraphology,
  nodeId: string,
  includeRoot = true,
) {
  const result = new Set([nodeId, ...graph.neighbors(nodeId)])
  const parentId = graph.getNodeAttribute(nodeId, 'parentId')
  if (parentId) result.add(parentId)
  if (includeRoot || nodeId === POLICY_GRAPH_ROOT_ID) result.add(POLICY_GRAPH_ROOT_ID)
  else result.delete(POLICY_GRAPH_ROOT_ID)
  return result
}

function focusNeighborhood(graph: PolicyGraphology, nodeId: string) {
  const attributes = graph.getNodeAttributes(nodeId)
  if (attributes.kind !== 'page' || attributes.childCount > 0 || !attributes.parentId) {
    return neighborhood(graph, nodeId, false)
  }

  // A content leaf should show its navigation path, not every sibling page in
  // the category. Siblings remain available when the category node is focused.
  return new Set([attributes.parentId, nodeId])
}

function forceSettings(graph: PolicyGraphology) {
  return {
    ...forceAtlas2.inferSettings(graph),
    adjustSizes: true,
    barnesHutOptimize: graph.order > 180,
    barnesHutTheta: 0.6,
    gravity: 0.12,
    scalingRatio: graph.order > 180 ? 14 : 10,
    slowDown: graph.order > 180 ? 18 : 12,
    strongGravityMode: false,
  }
}

export function usePolicyGraphScene({
  containerRef,
  graph,
  onSelectPage,
  reducedMotion,
  trailCanvasRef,
}: UsePolicyGraphSceneOptions): PolicyGraphSceneState {
  const rendererRef = useRef<Sigma<PolicyGraphNodeAttributes, PolicyGraphEdgeAttributes> | null>(null)
  const layoutRef = useRef<FA2Layout<PolicyGraphNodeAttributes, PolicyGraphEdgeAttributes> | null>(null)
  const hoveredNodeRef = useRef<string | null>(null)
  const focusedNodeRef = useRef<string | null>(null)
  const hoverScopeRef = useRef<Set<string>>(new Set())
  const focusScopeRef = useRef<Set<string>>(new Set())
  const activeParentRef = useRef<string | null>(null)
  const draggedNodeRef = useRef<string | null>(null)
  const dragStartRef = useRef<{ x: number; y: number } | null>(null)
  const isDraggingRef = useRef(false)
  const suppressClickUntilRef = useRef(0)
  const resumeLayoutAfterDragRef = useRef(false)
  const motionEnabledRef = useRef(true)
  const resetSceneRef = useRef<() => void>(() => undefined)
  const onSelectPageRef = useRef(onSelectPage)
  const [activeLabel, setActiveLabel] = useState<string | null>(null)
  const [focusedLabel, setFocusedLabel] = useState<string | null>(null)
  const [motionEnabled, setMotionEnabled] = useState(true)
  const [ready, setReady] = useState(false)
  const [zoomPercent, setZoomPercent] = useState(100)
  const effectiveMotionEnabled = motionEnabled && !reducedMotion

  useEffect(() => {
    onSelectPageRef.current = onSelectPage
  }, [onSelectPage])

  useEffect(() => {
    motionEnabledRef.current = effectiveMotionEnabled
  }, [effectiveMotionEnabled])

  const resetView = useCallback(() => {
    hoveredNodeRef.current = null
    focusedNodeRef.current = null
    hoverScopeRef.current = new Set()
    focusScopeRef.current = new Set()
    activeParentRef.current = null
    setActiveLabel(null)
    setFocusedLabel(null)
    resetSceneRef.current()
  }, [])

  const zoomIn = useCallback(() => {
    void rendererRef.current?.getCamera().animatedZoom({ duration: reducedMotion ? 0 : 220 })
  }, [reducedMotion])

  const zoomOut = useCallback(() => {
    void rendererRef.current?.getCamera().animatedUnzoom({ duration: reducedMotion ? 0 : 220 })
  }, [reducedMotion])

  const toggleMotion = useCallback(() => {
    if (reducedMotion) return
    const layout = layoutRef.current
    if (!layout) return
    if (layout.isRunning()) {
      layout.stop()
      motionEnabledRef.current = false
      setMotionEnabled(false)
    } else {
      layout.start()
      motionEnabledRef.current = true
      setMotionEnabled(true)
    }
  }, [reducedMotion])

  useEffect(() => {
    const container = containerRef.current
    const trailCanvas = trailCanvasRef.current
    if (!container || !trailCanvas) return

    if (reducedMotion) {
      forceAtlas2.assign(graph, {
        iterations: Math.min(140, Math.max(70, Math.round(graph.order * 0.35))),
        settings: forceSettings(graph),
      })
    }

    const isBaseVisible = (nodeId: string) => {
      const attributes = graph.getNodeAttributes(nodeId)
      if (focusScopeRef.current.has(nodeId)) return true
      return attributes.kind !== 'page' || attributes.parentId === activeParentRef.current
    }

    const renderer = new Sigma<PolicyGraphNodeAttributes, PolicyGraphEdgeAttributes>(
      graph,
      container,
      {
        allowInvalidContainer: false,
        autoCenter: true,
        autoRescale: true,
        defaultEdgeColor: '#a9c4e3',
        defaultNodeColor: '#3d8dff',
        defaultDrawNodeHover: drawPolicyGraphNodeHover,
        defaultDrawNodeLabel: drawPolicyGraphNodeLabel,
        enableEdgeEvents: false,
        hideEdgesOnMove: false,
        hideLabelsOnMove: true,
        labelColor: { color: '#17365d' },
        labelDensity: 0.8,
        labelFont: 'Inter, ui-sans-serif, system-ui, sans-serif',
        labelGridCellSize: 120,
        labelRenderedSizeThreshold: 5.7,
        labelSize: 12,
        labelWeight: '650',
        maxCameraRatio: 4.5,
        minCameraRatio: 0.07,
        minEdgeThickness: 0.35,
        renderEdgeLabels: false,
        renderLabels: true,
        stagePadding: 34,
        zIndex: true,
        nodeReducer: (nodeId, data) => {
          const result = { ...data }
          if (!isBaseVisible(nodeId)) {
            result.hidden = true
            return result
          }

          const focusedNode = focusedNodeRef.current
          const focusedKind = focusedNode
            ? graph.getNodeAttribute(focusedNode, 'kind')
            : null
          const preserveTopLevelContext = focusedKind !== 'root' && data.kind !== 'page'
          if (focusedNode && !focusScopeRef.current.has(nodeId) && !preserveTopLevelContext) {
            result.hidden = true
            return result
          }
          if (focusedNode && preserveTopLevelContext && !focusScopeRef.current.has(nodeId)) {
            result.color = DIM_NODE_COLOR
            result.size = data.size * 0.82
            result.forceLabel = data.kind === 'category'
            result.zIndex = 1
          }
          if (focusedNode && data.kind === 'page') {
            result.size = data.size * 1.16
            result.forceLabel = false
            result.zIndex = 6
          }

          const hoveredNode = hoveredNodeRef.current
          if (hoveredNode) {
            if (nodeId === hoveredNode) {
              result.color = ACTIVE_NODE_COLOR
              result.highlighted = true
              result.forceLabel = true
              result.size = data.size * 1.35
              result.zIndex = 12
            } else if (hoverScopeRef.current.has(nodeId)) {
              result.color = NEIGHBOR_NODE_COLOR
              result.forceLabel = data.kind !== 'page'
              result.size = data.size * 1.08
              result.zIndex = 8
            } else {
              result.color = DIM_NODE_COLOR
              result.forceLabel = false
              result.size = data.size * 0.76
            }
          } else if (focusedNode && nodeId === focusedNode) {
            result.color = ACTIVE_NODE_COLOR
            result.highlighted = true
            result.forceLabel = true
            result.size = data.size * 1.28
            result.zIndex = 12
          }

          if (draggedNodeRef.current === nodeId) {
            result.color = '#075bbb'
            result.highlighted = true
            result.zIndex = 20
          }
          return result
        },
        edgeReducer: (edgeId, data) => {
          const result = { ...data }
          const source = graph.source(edgeId)
          const target = graph.target(edgeId)
          if (!isBaseVisible(source) || !isBaseVisible(target)) {
            result.hidden = true
            return result
          }

          const focusedNode = focusedNodeRef.current
          const focusedKind = focusedNode
            ? graph.getNodeAttribute(focusedNode, 'kind')
            : null
          const isFocusedEdge = focusScopeRef.current.has(source) && focusScopeRef.current.has(target)
          const preserveTopLevelEdge = focusedKind !== 'root' && data.relationshipType === 'root'
          if (focusedNode && !isFocusedEdge && !preserveTopLevelEdge) {
              result.hidden = true
              return result
          }

          if (hoveredNodeRef.current) {
            const isActive = source === hoveredNodeRef.current || target === hoveredNodeRef.current
            result.color = isActive ? ACTIVE_EDGE_COLOR : DIM_EDGE_COLOR
            result.size = isActive ? Math.max(2.2, data.size * 2.5) : 0.35
            result.zIndex = isActive ? 10 : 0
          } else if (focusedNode) {
            const isActive = source === focusedNode || target === focusedNode
            result.color = isActive
              ? ACTIVE_EDGE_COLOR
              : preserveTopLevelEdge
                ? '#d7e2ee'
                : '#9dbbdd'
            result.size = isActive
              ? Math.max(2, data.size * 2.2)
              : preserveTopLevelEdge
                ? 0.45
                : data.size
          }
          return result
        },
      },
    )
    rendererRef.current = renderer
    const topLevelNodeIds = graph.filterNodes((_, attributes) => attributes.kind !== 'page')
    const getTopLevelBBox = () => {
      const topLevelX = topLevelNodeIds.map((nodeId) => graph.getNodeAttribute(nodeId, 'x'))
      const topLevelY = topLevelNodeIds.map((nodeId) => graph.getNodeAttribute(nodeId, 'y'))
      const topLevelPadding = 7
      return {
        x: [Math.min(...topLevelX) - topLevelPadding, Math.max(...topLevelX) + topLevelPadding] as [number, number],
        y: [Math.min(...topLevelY) - topLevelPadding, Math.max(...topLevelY) + topLevelPadding] as [number, number],
      }
    }
    renderer.setCustomBBox(getTopLevelBBox())
    renderer.refresh()

    const layoutGraph = graph.copy()
    layoutGraph
      .filterNodes((_, attributes) => attributes.kind === 'page')
      .forEach((nodeId) => layoutGraph.dropNode(nodeId))
    const syncLayoutPositions = () => {
      layoutGraph.forEachNode((nodeId, attributes) => {
        if (!graph.hasNode(nodeId)) return
        graph.mergeNodeAttributes(nodeId, { x: attributes.x, y: attributes.y })
      })
    }
    layoutGraph.on('eachNodeAttributesUpdated', syncLayoutPositions)

    const layout = new FA2Layout<PolicyGraphNodeAttributes, PolicyGraphEdgeAttributes>(
      layoutGraph,
      { settings: forceSettings(layoutGraph) },
    )
    layoutRef.current = layout
    const setLayoutScope = (parentId: string | null) => {
      const wasRunning = layout.isRunning()
      layout.stop()
      layoutGraph.forEachNode((nodeId, attributes) => {
        if (attributes.kind === 'category') {
          layoutGraph.setNodeAttribute(nodeId, 'fixed', nodeId === parentId)
        }
      })
      layoutGraph
        .filterNodes((_, attributes) => attributes.kind === 'page')
        .forEach((nodeId) => layoutGraph.dropNode(nodeId))

      if (parentId) {
        if (
          graph.hasNode(parentId)
          && graph.getNodeAttribute(parentId, 'kind') === 'page'
          && !layoutGraph.hasNode(parentId)
        ) {
          layoutGraph.addNode(parentId, {
            ...graph.getNodeAttributes(parentId),
            fixed: true,
          })
        }
        graph.neighbors(parentId)
          .filter((nodeId) => (
            graph.getNodeAttribute(nodeId, 'kind') === 'page'
            && graph.getNodeAttribute(nodeId, 'parentId') === parentId
          ))
          .forEach((nodeId) => {
            layoutGraph.addNode(nodeId, { ...graph.getNodeAttributes(nodeId), fixed: false })
          })
        graph.forEachEdge((edgeId, attributes, source, target) => {
          if (
            layoutGraph.hasNode(source)
            && layoutGraph.hasNode(target)
            && !layoutGraph.hasEdge(edgeId)
          ) {
            layoutGraph.addUndirectedEdgeWithKey(edgeId, source, target, { ...attributes })
          }
        })
      }
      if (wasRunning && motionEnabledRef.current && !reducedMotion) layout.start()
    }
    if (!reducedMotion && motionEnabledRef.current) layout.start()

    const updateHighlight = (nodeId: string | null) => {
      hoveredNodeRef.current = nodeId
      hoverScopeRef.current = nodeId ? neighborhood(graph, nodeId) : new Set()
      setActiveLabel(nodeId ? graph.getNodeAttribute(nodeId, 'label') : null)
      renderer.scheduleRefresh()
    }

    let focusResumeTimer = 0
    let resetResumeTimer = 0
    let initialFitTimer = 0
    let initialReadyFrame = 0
    let initialResumeTimer = 0
    const fitTopLevelCamera = (duration: number) => {
      renderer.setCustomBBox(getTopLevelBBox())
      renderer.refresh()
      const camera = renderer.getCamera()
      const state = { x: 0.5, y: 0.5, ratio: 1, angle: 0 }
      if (duration === 0) {
        camera.setState(state)
      } else {
        void camera.animate(state, { duration })
      }
    }
    resetSceneRef.current = () => {
      const shouldResumeLayout = layout.isRunning() && motionEnabledRef.current && !reducedMotion
      layout.stop()
      window.clearTimeout(focusResumeTimer)
      window.clearTimeout(resetResumeTimer)
      setLayoutScope(null)
      fitTopLevelCamera(reducedMotion ? 0 : 720)
      if (shouldResumeLayout) {
        resetResumeTimer = window.setTimeout(() => {
          if (motionEnabledRef.current && !draggedNodeRef.current) layout.start()
        }, reducedMotion ? 0 : 780)
      }
    }

    const focusNode = (
      nodeId: string,
      viewportPoint?: { x: number; y: number },
    ) => {
      const attributes = graph.getNodeAttributes(nodeId)
      const shouldResumeLayout = layout.isRunning() && motionEnabledRef.current && !reducedMotion
      layout.stop()
      window.clearTimeout(focusResumeTimer)
      focusedNodeRef.current = nodeId
      focusScopeRef.current = focusNeighborhood(graph, nodeId)
      const nextActiveParent = attributes.kind === 'category'
        ? nodeId
        : attributes.kind === 'page'
          ? attributes.childCount > 0
            ? nodeId
            : attributes.parentId ?? null
          : null
      const layoutScopeChanged = activeParentRef.current !== nextActiveParent
      activeParentRef.current = nextActiveParent
      if (layoutScopeChanged) setLayoutScope(activeParentRef.current)
      hoveredNodeRef.current = null
      hoverScopeRef.current = new Set()
      setActiveLabel(null)
      setFocusedLabel(attributes.label)
      renderer.refresh()

      const visiblePositions = [...focusScopeRef.current]
        .map((visibleNodeId) => renderer.getNodeDisplayData(visibleNodeId))
        .filter((data): data is NonNullable<typeof data> => Boolean(data && !data.hidden))
      const focusedPosition = renderer.getNodeDisplayData(nodeId)
      if (focusedPosition && visiblePositions.length) {
        const xValues = visiblePositions.map((data) => data.x)
        const yValues = visiblePositions.map((data) => data.y)
        const minX = Math.min(...xValues)
        const maxX = Math.max(...xValues)
        const minY = Math.min(...yValues)
        const maxY = Math.max(...yValues)
        const clusterSpan = Math.max(maxX - minX, maxY - minY)
        const camera = renderer.getCamera()
        const targetRatio = attributes.kind === 'root'
          ? 0.86
          : attributes.kind === 'category' || attributes.childCount > 0
            ? Math.min(0.95, Math.max(0.72, clusterSpan * 1.9))
            : Math.min(0.9, Math.max(0.28, clusterSpan * 1.9))
        void camera.animate(
          {
            x: focusedPosition.x,
            y: focusedPosition.y,
            ratio: targetRatio,
          },
          { duration: reducedMotion ? 0 : 780 },
        ).then(() => {
          if (focusedNodeRef.current !== nodeId || rendererRef.current !== renderer) return
          const settledPosition = renderer.getNodeDisplayData(nodeId)
          if (!settledPosition || settledPosition.hidden) return
          void camera.animate(
            { x: settledPosition.x, y: settledPosition.y },
            { duration: reducedMotion ? 0 : 180 },
          )
        })
      }
      if (shouldResumeLayout) {
        focusResumeTimer = window.setTimeout(() => {
          if (motionEnabledRef.current && !draggedNodeRef.current) layout.start()
        }, reducedMotion ? 0 : 1020)
      }
      if (attributes.kind === 'page' && viewportPoint) {
        const viewportWidth = containerRef.current?.getBoundingClientRect().width ?? 0
        const panelWidth = Math.min(460, Math.max(0, viewportWidth - 28))
        const panelLeft = viewportWidth - 14 - panelWidth
        onSelectPageRef.current(nodeId, {
          x: viewportPoint.x - panelLeft,
          y: viewportPoint.y - 14,
        })
      } else {
        onSelectPageRef.current(attributes.kind === 'page' ? nodeId : null)
      }
    }

    const endDrag = () => {
      const draggedNode = draggedNodeRef.current
      if (!draggedNode) return
      draggedNodeRef.current = null
      dragStartRef.current = null
      isDraggingRef.current = false
      renderer.getCamera().enable()
      renderer.scheduleRefresh()
      if (resumeLayoutAfterDragRef.current && motionEnabledRef.current && !reducedMotion) {
        window.setTimeout(() => layout.start(), 120)
      }
      resumeLayoutAfterDragRef.current = false
    }

    renderer.on('enterNode', ({ node }) => updateHighlight(node))
    renderer.on('leaveNode', () => updateHighlight(null))
    renderer.on('clickNode', ({ event, node }) => {
      if (performance.now() < suppressClickUntilRef.current) return
      focusNode(node, { x: event.x, y: event.y })
    })
    renderer.on('clickStage', () => resetView())
    renderer.on('downNode', ({ event, node }) => {
      event.preventSigmaDefault()
      draggedNodeRef.current = node
      dragStartRef.current = { x: event.x, y: event.y }
      isDraggingRef.current = false
      resumeLayoutAfterDragRef.current = layout.isRunning()
      layout.stop()
      if (!renderer.getCustomBBox()) renderer.setCustomBBox(renderer.getBBox())
      renderer.getCamera().disable()
      renderer.scheduleRefresh()
    })
    renderer.on('moveBody', ({ event }) => {
      const draggedNode = draggedNodeRef.current
      if (!draggedNode) return
      const dragStart = dragStartRef.current
      if (!isDraggingRef.current && dragStart) {
        const distance = Math.hypot(event.x - dragStart.x, event.y - dragStart.y)
        if (distance < 5) return
        isDraggingRef.current = true
        suppressClickUntilRef.current = performance.now() + 180
      }
      const position = renderer.viewportToGraph({ x: event.x, y: event.y })
      graph.mergeNodeAttributes(draggedNode, position)
      if (layoutGraph.hasNode(draggedNode)) {
        layoutGraph.mergeNodeAttributes(draggedNode, position)
      }
      renderer.scheduleRefresh({
        partialGraph: { nodes: [draggedNode] },
        layoutUnchange: true,
      })
    })
    renderer.on('upNode', endDrag)
    renderer.on('upStage', endDrag)
    renderer.getMouseCaptor().on('mouseup', endDrag)

    let lastZoomUpdate = 0
    renderer.getCamera().on('updated', ({ ratio }) => {
      const now = performance.now()
      if (now - lastZoomUpdate < 120) return
      lastZoomUpdate = now
      setZoomPercent(Math.round(100 / ratio))
    })

    const handleVisibilityChange = () => {
      if (document.visibilityState === 'hidden') {
        layout.stop()
      } else if (motionEnabledRef.current && !reducedMotion && !draggedNodeRef.current) {
        layout.start()
      }
    }
    document.addEventListener('visibilitychange', handleVisibilityChange)

    const revealFittedScene = () => {
      renderer.resize(true)
      fitTopLevelCamera(0)
      initialReadyFrame = window.requestAnimationFrame(() => setReady(true))
    }
    if (reducedMotion) {
      revealFittedScene()
    } else {
      // Let the top-level force layout establish its real bounds while the graph
      // is hidden, then reveal the already-fitted scene with no visible zoom.
      initialFitTimer = window.setTimeout(() => {
        const shouldResumeLayout = layout.isRunning() && motionEnabledRef.current
        layout.stop()
        revealFittedScene()
        if (shouldResumeLayout) {
          initialResumeTimer = window.setTimeout(() => {
            if (motionEnabledRef.current && !draggedNodeRef.current) layout.start()
          }, 80)
        }
      }, 420)
    }

    const trailContext = trailCanvas.getContext('2d')
    let trailFrame = 0
    let trailPixelRatio = 1
    const drawTrails = (timestamp: number) => {
      if (!trailContext || reducedMotion) return
      const bounds = trailCanvas.getBoundingClientRect()
      trailPixelRatio = Math.min(window.devicePixelRatio || 1, 1.5)
      const targetWidth = Math.max(1, Math.round(bounds.width * trailPixelRatio))
      const targetHeight = Math.max(1, Math.round(bounds.height * trailPixelRatio))
      if (trailCanvas.width !== targetWidth || trailCanvas.height !== targetHeight) {
        trailCanvas.width = targetWidth
        trailCanvas.height = targetHeight
        trailContext.setTransform(trailPixelRatio, 0, 0, trailPixelRatio, 0, 0)
      }
      trailContext.clearRect(0, 0, bounds.width, bounds.height)
      trailContext.globalCompositeOperation = 'lighter'

      const activeNode = hoveredNodeRef.current ?? focusedNodeRef.current
      const edgeIds = activeNode
        ? graph.edges(activeNode).slice(0, 48)
        : graph.filterEdges((_, attributes) => attributes.relationshipType === 'root').slice(0, 18)

      edgeIds.forEach((edgeId, index) => {
        const sourceAttributes = graph.getNodeAttributes(graph.source(edgeId))
        const targetAttributes = graph.getNodeAttributes(graph.target(edgeId))
        const sourceId = graph.source(edgeId)
        const targetId = graph.target(edgeId)
        if (!isBaseVisible(sourceId) || !isBaseVisible(targetId)) return
        if (
          focusedNodeRef.current
          && (!focusScopeRef.current.has(sourceId) || !focusScopeRef.current.has(targetId))
        ) return
        const source = renderer.graphToViewport(sourceAttributes)
        const target = renderer.graphToViewport(targetAttributes)
        const progress = (timestamp * 0.00022 + index * 0.137) % 1
        const tailProgress = Math.max(0, progress - 0.12)
        const startX = source.x + (target.x - source.x) * tailProgress
        const startY = source.y + (target.y - source.y) * tailProgress
        const endX = source.x + (target.x - source.x) * progress
        const endY = source.y + (target.y - source.y) * progress
        const gradient = trailContext.createLinearGradient(startX, startY, endX, endY)
        gradient.addColorStop(0, 'rgba(38, 121, 216, 0)')
        gradient.addColorStop(1, activeNode ? 'rgba(0, 113, 203, 0.86)' : 'rgba(62, 139, 224, 0.42)')
        trailContext.strokeStyle = gradient
        trailContext.lineWidth = activeNode ? 1.9 : 1.1
        trailContext.beginPath()
        trailContext.moveTo(startX, startY)
        trailContext.lineTo(endX, endY)
        trailContext.stroke()
        trailContext.fillStyle = activeNode ? '#0878d1' : '#78ace7'
        trailContext.beginPath()
        trailContext.arc(endX, endY, activeNode ? 2.1 : 1.25, 0, Math.PI * 2)
        trailContext.fill()
      })

      trailContext.globalCompositeOperation = 'source-over'
      trailFrame = window.requestAnimationFrame(drawTrails)
    }
    if (!reducedMotion) trailFrame = window.requestAnimationFrame(drawTrails)

    return () => {
      document.removeEventListener('visibilitychange', handleVisibilityChange)
      window.clearTimeout(focusResumeTimer)
      window.clearTimeout(resetResumeTimer)
      window.clearTimeout(initialFitTimer)
      window.clearTimeout(initialResumeTimer)
      window.cancelAnimationFrame(initialReadyFrame)
      window.cancelAnimationFrame(trailFrame)
      resetSceneRef.current = () => undefined
      layoutGraph.removeListener('eachNodeAttributesUpdated', syncLayoutPositions)
      layout.kill()
      renderer.kill()
      layoutRef.current = null
      rendererRef.current = null
    }
  }, [containerRef, graph, reducedMotion, resetView, trailCanvasRef])

  return {
    activeLabel,
    focusedLabel,
    motionEnabled: effectiveMotionEnabled,
    ready,
    resetView,
    toggleMotion,
    zoomIn,
    zoomOut,
    zoomPercent,
  }
}
