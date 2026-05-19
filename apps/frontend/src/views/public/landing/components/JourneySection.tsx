import type { RefObject } from 'react'
import { londonProcessSkylineIllustration } from '../../../../assets'
import { JOURNEY_STAGES } from '../landingContent'
import type { JourneyStageId } from '../landing.types'

type JourneySectionProps = {
  activeStage: JourneyStageId
  journeyProgress: number
  listRef: RefObject<HTMLDivElement | null>
  stageRefs: RefObject<Array<HTMLElement | null>>
  visibleStages: Set<JourneyStageId>
}

const STAGE_ICON_CLASS_BY_ID: Record<JourneyStageId, string> = {
  facts: 'chat',
  policy: 'shield',
  evidence: 'document',
  review: 'chart',
  workspace: 'people',
}

const PROCESS_SECTION_CLASS =
  'lp-journey-process relative isolate overflow-hidden bg-[#00245d] py-[78px] text-white'

const PROCESS_HEADING_CLASS =
  'lp-journey-heading relative z-[1] mx-auto w-[var(--lp-content)] pb-14 max-[640px]:pb-10'

const PROCESS_LAYOUT_CLASS =
  'relative z-[1] mx-auto grid w-[var(--lp-content-narrow)]'

const PROCESS_LIST_CLASS =
  'relative grid gap-[72px] py-[22px] pb-[72px] max-[980px]:gap-9 max-[980px]:pl-14 max-[700px]:pl-9 max-[520px]:pl-0'

const PROCESS_LINE_CLASS =
  'absolute left-1/2 top-[18px] bottom-0 w-0.5 -translate-x-1/2 rounded-full bg-[linear-gradient(180deg,rgba(121,182,255,0.2),rgba(121,182,255,0.72)_14%,rgba(121,182,255,0.72)_84%,rgba(121,182,255,0.16)),linear-gradient(180deg,transparent,rgba(255,255,255,0.42),transparent)] shadow-[0_0_18px_rgba(67,137,255,0.32)] pointer-events-none max-[980px]:left-6 max-[520px]:hidden'

const PROCESS_CARD_BASE_CLASS =
  'lp-process-card relative grid min-h-[184px] w-[min(520px,calc(50%_-_54px))] grid-cols-[92px_minmax(0,1fr)] items-center gap-6 rounded-[14px] border border-[rgba(224,235,249,0.86)] bg-gradient-to-br from-white to-[#f0f7ff] py-[30px] pl-[24px] pr-8 text-[#0d2859] shadow-[0_24px_54px_rgba(0,15,48,0.26),inset_0_1px_0_rgba(255,255,255,0.92)] transition-[transform,box-shadow] duration-200 max-[980px]:w-full max-[980px]:justify-self-stretch max-[700px]:min-h-0 max-[700px]:grid-cols-1 max-[700px]:gap-[18px] max-[700px]:px-5 max-[700px]:py-6 max-[520px]:shadow-[0_18px_42px_rgba(0,15,48,0.22),inset_0_1px_0_rgba(255,255,255,0.92)]'

export function JourneySection({ activeStage, listRef, stageRefs, visibleStages }: JourneySectionProps) {
  return (
    <section className={PROCESS_SECTION_CLASS} id="journey" aria-labelledby="journey-title">
      <img className="lp-process-skyline" src={londonProcessSkylineIllustration} alt="" aria-hidden="true" />
      <div className="lp-process-field" aria-hidden="true" />

      <div className={PROCESS_HEADING_CLASS}>
        <h2 id="journey-title">专业流程护航</h2>
      </div>

      <div className={PROCESS_LAYOUT_CLASS}>
        <div className={PROCESS_LIST_CLASS} ref={listRef}>
          <div className={PROCESS_LINE_CLASS} aria-hidden="true" />
          {JOURNEY_STAGES.map((stage, index) => (
            <article
              className={[
                PROCESS_CARD_BASE_CLASS,
                index % 2 === 0 ? 'justify-self-start' : 'justify-self-end max-[980px]:justify-self-stretch',
                index % 2 === 0 ? 'lp-process-card-left' : 'lp-process-card-right',
                activeStage === stage.id ? '-translate-y-1 shadow-[0_30px_66px_rgba(0,15,48,0.32),0_0_0_1px_rgba(116,180,255,0.16)]' : '',
                visibleStages.has(stage.id) ? 'has-entered' : '',
              ].join(' ')}
              data-stage={stage.id}
              key={stage.id}
              ref={(element) => {
                stageRefs.current[index] = element
              }}
            >
              <span className="lp-stage-sprout" aria-hidden="true">
                <span className="lp-stage-stem" />
                <span className="lp-stage-node" />
              </span>
              <span className={`lp-stage-icon is-${STAGE_ICON_CLASS_BY_ID[stage.id]} max-[700px]:h-[78px] max-[700px]:w-[78px] max-[700px]:rounded-[18px]`} aria-hidden="true" />
              <div className="relative z-[1] min-w-0">
                <div className="flex items-baseline gap-4 max-[700px]:gap-3">
                  <span className="min-w-12 text-[31px] font-black leading-none text-[#0f62fe] max-[700px]:text-[27px] max-[420px]:min-w-10">{stage.step}</span>
                  <h3 className="m-0 whitespace-nowrap font-['Microsoft_YaHei_UI','Noto_Sans_SC','PingFang_SC','Segoe_UI',sans-serif] text-[24px] font-black leading-[1.2] text-[#08245b] max-[700px]:whitespace-normal max-[700px]:text-[22px]">
                    {stage.title}
                  </h3>
                </div>
                <p className="mt-[18px] mb-0 text-[15px] font-semibold leading-[1.7] text-[#526985]">{stage.body}</p>
                <ul className="mt-5 flex list-none flex-wrap gap-2.5 p-0 max-[420px]:gap-2">
                  {stage.bullets.map((bullet) => (
                    <li className="min-h-[34px] rounded-full border border-[#d9e6f5] bg-[#f8fbff] px-4 py-2 text-[13px] font-extrabold text-[#526985] max-[420px]:px-3" key={bullet}>
                      {bullet}
                    </li>
                  ))}
                </ul>
              </div>
            </article>
          ))}
        </div>
      </div>
    </section>
  )
}
