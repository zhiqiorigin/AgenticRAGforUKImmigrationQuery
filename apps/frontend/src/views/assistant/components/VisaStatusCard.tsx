const STATUS_ITEMS = [
  { label: '基本信息评估', state: 'done' },
  { label: '资格要求匹配', state: 'done' },
  { label: '材料清单生成', state: 'done' },
  { label: '费用预算', state: 'done' },
  { label: '雇主担保确认', state: 'pending' },
  { label: '材料准备中', state: 'pending' },
  { label: '递交申请', state: 'pending' },
  { label: '等待结果', state: 'pending' },
] as const

export function VisaStatusCard() {
  return (
    <section className="assistant-rail-card">
      <div className="rail-card-header">
        <h2>签证状态检查清单</h2>
        <strong>4/8 已完成</strong>
      </div>
      <div className="rail-progress" aria-hidden="true">
        <span />
      </div>
      <div className="rail-checklist">
        {STATUS_ITEMS.map((item) => (
          <div className="rail-check-row" data-state={item.state} key={item.label}>
            <span aria-hidden="true">{item.state === 'done' ? '✓' : ''}</span>
            <strong>{item.label}</strong>
          </div>
        ))}
      </div>
    </section>
  )
}
