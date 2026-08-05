import { useEffect, useMemo, useRef, useState, type CSSProperties } from 'react'
import * as echarts from 'echarts/core'
import type { EChartsCoreOption } from 'echarts/core'
import { BarChart, LineChart } from 'echarts/charts'
import { GridComponent, TooltipComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'

echarts.use([BarChart, LineChart, GridComponent, TooltipComponent, CanvasRenderer])

type ChartProps = {
  option: EChartsCoreOption
  label: string
  className?: string
  style?: CSSProperties
}

function OperationsChart({ option, label, className = '', style }: ChartProps) {
  const chartRoot = useRef<HTMLDivElement>(null)
  const [isVisible, setIsVisible] = useState(false)

  useEffect(() => {
    const element = chartRoot.current
    if (!element) return
    if (!('IntersectionObserver' in window)) {
      setIsVisible(true)
      return
    }
    const observer = new IntersectionObserver(([entry]) => {
      if (!entry?.isIntersecting) return
      setIsVisible(true)
      observer.disconnect()
    }, { rootMargin: '160px 0px' })
    observer.observe(element)
    return () => observer.disconnect()
  }, [])

  useEffect(() => {
    if (!isVisible || !chartRoot.current) return
    const chart = echarts.init(chartRoot.current, undefined, { renderer: 'canvas' })
    chart.setOption(option, { notMerge: true, lazyUpdate: true })
    const observer = new ResizeObserver(() => chart.resize())
    observer.observe(chartRoot.current)
    return () => {
      observer.disconnect()
      chart.dispose()
    }
  }, [isVisible, option])

  return <div ref={chartRoot} className={`operations-chart ${className}`.trim()} style={style} role="img" aria-label={label} />
}

export function MetricSparkline({ values, color, label }: { values: number[]; color: string; label: string }) {
  const option = useMemo<EChartsCoreOption>(() => ({
    animationDuration: 720,
    animationDurationUpdate: 520,
    animationEasing: 'cubicOut',
    animationEasingUpdate: 'cubicInOut',
    grid: { left: 2, right: 2, top: 6, bottom: 2 },
    xAxis: { type: 'category', show: false, boundaryGap: false, data: values.map((_, index) => index) },
    yAxis: { type: 'value', show: false, min: (value: { min: number }) => value.min * .9 },
    series: [{
      type: 'line',
      data: values,
      smooth: .35,
      symbol: 'none',
      lineStyle: { width: 2, color },
      areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: `${color}33` }, { offset: 1, color: `${color}00` }] } },
    }],
  }), [color, values])
  return values.length < 2
    ? <div className="operations-sparkline-pending" role="img" aria-label={`${label}. More data is needed to show a trend.`}><span style={{ color }}><i /></span><small>Awaiting trend</small></div>
    : <OperationsChart option={option} label={label} className="operations-sparkline" />
}

export type RequestTrendPoint = {
  timestamp: string
  requests: number
  requestErrors: number
}

export function RequestTrendChart({ items, interval }: { items: RequestTrendPoint[]; interval: 'hour' | 'day' }) {
  const labels = items.map((item) => new Date(item.timestamp).toLocaleString([], interval === 'hour' ? { hour: '2-digit', minute: '2-digit' } : { month: 'short', day: 'numeric' }))
  const option = useMemo<EChartsCoreOption>(() => ({
    animationDuration: 900,
    animationDurationUpdate: 650,
    animationEasing: 'cubicOut',
    animationEasingUpdate: 'cubicInOut',
    grid: { left: 42, right: 14, top: 12, bottom: 24 },
    tooltip: {
      trigger: 'axis',
      backgroundColor: '#102b51',
      borderWidth: 0,
      textStyle: { color: '#fff', fontSize: 12 },
    },
    xAxis: { type: 'category', boundaryGap: false, data: labels, axisLine: { lineStyle: { color: '#dce5ef' } }, axisTick: { show: false }, axisLabel: { color: '#8492a5', fontSize: 11 } },
    yAxis: { type: 'value', minInterval: 1, axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: '#8492a5', fontSize: 11 }, splitLine: { lineStyle: { color: '#e9eef4', type: 'dashed' } } },
    series: [
      { name: 'Requests', type: 'line', data: items.map((item) => item.requests), smooth: .32, symbol: items.length === 1 ? 'circle' : 'none', symbolSize: 7, lineStyle: { width: 2.4, color: '#1671e8' }, itemStyle: { color: '#1671e8' }, areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: 'rgba(22,113,232,.28)' }, { offset: 1, color: 'rgba(22,113,232,.02)' }] } } },
      { name: 'Errors', type: 'line', data: items.map((item) => item.requestErrors), smooth: .3, symbol: items.length === 1 ? 'circle' : 'none', symbolSize: 5, lineStyle: { width: 1.8, color: '#ef695d', type: 'dashed' }, itemStyle: { color: '#ef695d' } },
    ],
  }), [items, labels])
  return <OperationsChart option={option} label="BFF request and error trend" className="operations-request-chart" />
}

export type FrontendTelemetryTrendPoint = {
  timestamp: string
  events: number
  userActions: number
  apiFailed: number
  sseFailed: number
}

export function FrontendTelemetryTrendChart({ items, interval }: { items: FrontendTelemetryTrendPoint[]; interval: 'hour' | 'day' }) {
  const labels = items.map((item) => new Date(item.timestamp).toLocaleString([], interval === 'hour' ? { hour: '2-digit', minute: '2-digit' } : { month: 'short', day: 'numeric' }))
  const option = useMemo<EChartsCoreOption>(() => ({
    animationDuration: 820,
    animationDurationUpdate: 600,
    animationEasing: 'cubicOut',
    animationEasingUpdate: 'cubicInOut',
    grid: { left: 42, right: 14, top: 12, bottom: 24 },
    tooltip: { trigger: 'axis', backgroundColor: '#102b51', borderWidth: 0, textStyle: { color: '#fff', fontSize: 12 } },
    xAxis: { type: 'category', boundaryGap: false, data: labels, axisLine: { lineStyle: { color: '#dce5ef' } }, axisTick: { show: false }, axisLabel: { color: '#8492a5', fontSize: 11 } },
    yAxis: { type: 'value', minInterval: 1, axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: '#8492a5', fontSize: 11 }, splitLine: { lineStyle: { color: '#e9eef4', type: 'dashed' } } },
    series: [
      { name: 'All events', type: 'line', data: items.map((item) => item.events), smooth: .3, symbol: 'none', lineStyle: { width: 2.3, color: '#176fe5' }, itemStyle: { color: '#176fe5' }, areaStyle: { color: 'rgba(23,111,229,.1)' } },
      { name: 'User actions', type: 'line', data: items.map((item) => item.userActions), smooth: .28, symbol: 'none', lineStyle: { width: 1.8, color: '#12a978' }, itemStyle: { color: '#12a978' } },
      { name: 'Failures', type: 'line', data: items.map((item) => item.apiFailed + item.sseFailed), smooth: .25, symbol: 'none', lineStyle: { width: 1.6, color: '#e35b62', type: 'dashed' }, itemStyle: { color: '#e35b62' } },
    ],
  }), [items, labels])
  return <OperationsChart option={option} label="Frontend telemetry event, user action and failure trend" className="operations-request-chart" />
}

export function EventActivityChart({ events }: { events: Array<{ name: string; count: number }> }) {
  const option = useMemo<EChartsCoreOption>(() => ({
    animationDuration: 760,
    animationDurationUpdate: 520,
    animationEasing: 'cubicOut',
    animationEasingUpdate: 'cubicInOut',
    grid: { top: 4, right: 34, bottom: 4, left: 128, containLabel: false },
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow', shadowStyle: { color: 'rgba(18, 97, 184, 0.06)' } },
      backgroundColor: '#17233a',
      borderWidth: 0,
      textStyle: { color: '#fff', fontSize: 12 },
      formatter: (params: unknown) => {
        const item = Array.isArray(params) ? params[0] as { name?: string; value?: number } : null
        return item ? `${item.name ?? ''}<br/><strong>${Number(item.value ?? 0).toLocaleString()}</strong> events` : ''
      },
    },
    xAxis: { type: 'value', minInterval: 1, show: false },
    yAxis: {
      type: 'category',
      inverse: true,
      data: events.map((event) => event.name),
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: '#6d7f94', fontSize: 10, width: 116, overflow: 'truncate', ellipsis: '…' },
    },
    series: [{
      type: 'bar',
      data: events.map((event) => event.count),
      barWidth: 12,
      showBackground: true,
      backgroundStyle: { color: '#eef3f7', borderRadius: 8 },
      itemStyle: { color: { type: 'linear', x: 0, y: 0, x2: 1, y2: 0, colorStops: [{ offset: 0, color: '#69a7d8' }, { offset: 1, color: '#2d78bb' }] }, borderRadius: 8 },
      animationDelay: (index: number) => index * 70,
      label: { show: true, position: 'right', color: '#49647e', fontWeight: 700, fontSize: 11 },
    }],
  }), [events])

  const summary = events.map((event) => `${event.name}: ${event.count}`).join(', ')
  return <OperationsChart option={option} label={`Product event activity. ${summary}`} />
}

const STATUS_COLORS: Record<string, string> = {
  completed: '#2a8a70',
  started: '#4c86c9',
  failed: '#d05d55',
  timeout: '#db8b3b',
  cancelled: '#8c76b8',
  client_disconnect: '#77879b',
  upstream_error: '#b85066',
}

export function RunHealthChart({ lifecycle }: { lifecycle: Array<{ status: string; count: number }> }) {
  const items = lifecycle.filter((item) => item.count > 0)
  const total = items.reduce((sum, item) => sum + item.count, 0)
  const option = useMemo<EChartsCoreOption>(() => ({
    animationDuration: 820,
    animationDurationUpdate: 560,
    animationEasing: 'cubicOut',
    animationEasingUpdate: 'cubicInOut',
    grid: { left: 0, right: 0, top: 12, bottom: 12 },
    tooltip: {
      trigger: 'item',
      backgroundColor: '#17233a',
      borderWidth: 0,
      textStyle: { color: '#fff', fontSize: 11 },
      formatter: (params: unknown) => {
        const item = params as { seriesName?: string; value?: number }
        const count = Number(item.value ?? 0)
        return `${item.seriesName ?? ''}<br/><strong>${count.toLocaleString()}</strong> runs · ${total ? Math.round(count / total * 100) : 0}%`
      },
    },
    xAxis: { type: 'value', max: total || 1, show: false },
    yAxis: { type: 'category', data: ['Runs'], show: false },
    series: [
      { name: 'Total', type: 'bar', data: [total], barWidth: 18, barGap: '-100%', silent: true, tooltip: { show: false }, itemStyle: { color: '#edf2f7', borderRadius: 9 }, z: 0 },
      ...items.map((item, index) => ({
        name: item.status.replaceAll('_', ' '),
        type: 'bar' as const,
        stack: 'status',
        data: [{ value: item.count, itemStyle: { color: STATUS_COLORS[item.status] ?? '#91a0b3', borderRadius: items.length === 1 ? 9 : index === 0 ? [9, 0, 0, 9] : index === items.length - 1 ? [0, 9, 9, 0] : 0 } }],
        barWidth: 18,
        label: { show: item.count / total >= .12, position: 'inside', formatter: `${Math.round(item.count / total * 100)}%`, color: '#fff', fontSize: 9, fontWeight: 700 },
        emphasis: { focus: 'series' },
        z: 2,
      })),
    ],
  }), [items, total])

  const summary = items.map((item) => `${item.status}: ${item.count}`).join(', ')
  return <OperationsChart option={option} label={`Agent run status distribution. ${summary}`} />
}

export function TokenDistributionChart({ items }: { items: Array<{ handler: string; totalTokens: number }> }) {
  const activeItems = items.filter((item) => item.totalTokens > 0).sort((a, b) => b.totalTokens - a.totalTokens).slice(0, 6)
  const total = activeItems.reduce((sum, item) => sum + item.totalTokens, 0)
  const colors = ['#176fe5', '#12b981', '#f59c19', '#7958c7', '#e15f67', '#56a7d8']
  const compact = (value: number) => new Intl.NumberFormat(undefined, { notation: 'compact', maximumFractionDigits: 1 }).format(value)

  return <div className={`operations-token-distribution${activeItems.length === 1 ? ' is-single' : ''}`} aria-label="Token usage distribution by Agent handler">
    <div className="operations-token-total"><div><span>Total tokens</span><strong>{compact(total)}</strong></div><small>{activeItems.length} {activeItems.length === 1 ? 'handler' : 'handlers'}</small></div>
    <div className="operations-token-handlers" role="list">{activeItems.map((item, index) => {
      const share = total ? item.totalTokens / total * 100 : 0
      return <div className="operations-token-handler" role="listitem" key={item.handler}>
        <div className="operations-token-handler-row"><span><i style={{ background: colors[index] }}>{index + 1}</i><strong title={item.handler}>{item.handler}</strong></span><span><strong>{compact(item.totalTokens)}</strong><small>{share.toFixed(0)}%</small></span></div>
        {activeItems.length > 1 ? <div className="operations-token-meter"><span style={{ width: `${share}%`, background: colors[index] }} /></div> : <div className="operations-token-single-label"><span style={{ color: colors[index] }}>All recorded usage</span></div>}
      </div>
    })}</div>
  </div>
}
