import { useState, type FormEvent } from 'react'
import type { CreateApplicationInput } from '../../../features/application/types'
import { useApplicationStore } from '../../../store/useApplicationStore'

type CreateApplicationPageProps = {
  resolveText: (value: string) => string
  hasExistingApplications?: boolean
  onOpenApplications?: () => void
}

export function CreateApplicationPage({
  resolveText,
  hasExistingApplications = false,
  onOpenApplications,
}: CreateApplicationPageProps) {
  const createApplication = useApplicationStore((state) => state.createApplication)
  const syncStatus = useApplicationStore((state) => state.syncStatus)
  const syncError = useApplicationStore((state) => state.syncError)
  const [route, setRoute] = useState<CreateApplicationInput['route']>('student')
  const [location, setLocation] = useState<CreateApplicationInput['location']>('unknown')
  const [goal, setGoal] = useState('')
  const [step, setStep] = useState(1)

  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (step < 3) {
      setStep((current) => current + 1)
      return
    }
    void createApplication({
      route,
      location,
      goal: goal.trim() || '准备英国签证申请',
    })
  }

  const routeLabel = route === 'unknown'
    ? '尚未确认'
    : resolveText(
        route === 'student'
          ? 'Student visa'
          : route === 'skilled-worker'
            ? 'Skilled Worker visa'
            : route === 'family'
              ? 'Family visa'
              : 'Standard Visitor visa',
      )
  const locationLabel = location === 'unknown'
    ? '尚未提供'
    : location === 'inside'
      ? '英国境内'
      : '英国境外'

  return (
    <div className="application-empty-page">
      <section className="application-create-card" aria-labelledby="create-application-title">
        <span className="page-kicker">我的申请</span>
        <h1 id="create-application-title">创建你的申请工作区</h1>
        <p>
          先提供创建第一个版本所需的基础信息。不确定的内容可以暂时留空，之后由 AI
          助手继续确认。
        </p>
        {hasExistingApplications && onOpenApplications ? (
          <button
            type="button"
            className="return-applications-action"
            onClick={onOpenApplications}
          >
            ← 返回我的申请
          </button>
        ) : null}
        <div className="create-progress" aria-label={`第 ${step} 步，共 3 步`}>
          {[1, 2, 3].map((item) => (
            <span data-active={item <= step} key={item} />
          ))}
        </div>
        <form onSubmit={submit}>
          {step === 1 ? (
            <fieldset className="choice-grid">
              <legend>你准备申请哪种签证？</legend>
              {[
                ['student', '学生签证', '在英国教育机构学习'],
                ['skilled-worker', '技术工人签证', '为持牌雇主工作'],
                ['family', '家庭签证', '与伴侣或家人团聚'],
                ['visitor', '旅游访问签证', '赴英旅游或探访家人朋友'],
                ['unknown', '我还不确定', '先创建签证类型探索计划'],
              ].map(([value, label, copy]) => (
                <label data-selected={route === value} key={value}>
                  <input
                    type="radio"
                    name="route"
                    value={value}
                    checked={route === value}
                    onChange={() => setRoute(value as CreateApplicationInput['route'])}
                  />
                  <strong>{label}</strong>
                  <span>{copy}</span>
                </label>
              ))}
            </fieldset>
          ) : null}
          {step === 2 ? (
            <div className="form-stack">
              <label>
                <span>你计划从哪里提交申请？</span>
                <select
                  value={location}
                  onChange={(event) => {
                    setLocation(event.target.value as CreateApplicationInput['location'])
                  }}
                >
                  <option value="unknown">暂时不确定</option>
                  <option value="inside">英国境内</option>
                  <option value="outside">英国境外</option>
                </select>
              </label>
              <label>
                <span>你的签证申请目标是什么？</span>
                <textarea
                  value={goal}
                  onChange={(event) => setGoal(event.target.value)}
                  rows={4}
                  placeholder="例如：计划在九月开始硕士课程，并准备所需的支持材料。"
                />
              </label>
            </div>
          ) : null}
          {step === 3 ? (
            <div className="creation-review">
              <h2>确认第一个版本</h2>
              <dl>
                <div>
                  <dt>签证类型</dt>
                  <dd>{routeLabel}</dd>
                </div>
                <div>
                  <dt>申请地点</dt>
                  <dd>{locationLabel}</dd>
                </div>
                <div>
                  <dt>申请目标</dt>
                  <dd>{goal.trim() || '准备英国签证申请'}</dd>
                </div>
              </dl>
              <p>
                系统会根据签证类型创建可编辑的申请字段、办理步骤和材料清单。此操作不会向
                GOV.UK 提交任何内容。
              </p>
            </div>
          ) : null}
          {syncError ? (
            <p className="form-error" role="alert">
              {syncError}
            </p>
          ) : null}
          <div className="form-actions">
            {step > 1 ? (
              <button
                type="button"
                className="secondary-action"
                disabled={syncStatus === 'syncing'}
                onClick={() => setStep((current) => current - 1)}
              >
                上一步
              </button>
            ) : null}
            <button
              type="submit"
              className="primary-action"
              disabled={syncStatus === 'syncing'}
            >
              {step === 3
                ? syncStatus === 'syncing'
                  ? '正在创建…'
                  : '创建我的申请'
                : '继续'}
            </button>
          </div>
        </form>
      </section>
    </div>
  )
}
