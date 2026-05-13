# Veridex 门户网站设计方案

## 1. 目标与判断

当前门户页应承担两个任务：

1. 在用户进入工作台前，快速建立对 Veridex 的产品理解：它不是普通签证咨询网站，而是一个围绕“事实收集、政策引用、材料准备、可靠性复核”的 UK visa policy and evidence assistant。
2. 通过高质量滚动叙事，让用户直观看到系统会在签证申请流程的不同阶段提供什么帮助。

可以借鉴 Apple 官网的动效方法，但不建议直接模仿其消费电子发布页的视觉语言。Veridex 面向签证和证据准备，核心气质应是专业、克制、可信。Apple 式体验应体现在：

- 大面积留白和强视觉焦点。
- 滚动驱动的阶段切换。
- 固定主视觉随着页面滚动改变状态。
- 文案短、清晰、有节奏。
- 动效服务于理解流程，而不是炫技。

粒子效果可以使用，但应表现为“证据节点、政策引用、材料流转、状态连接”的数据化粒子，而不是装饰性星空、霓虹光点或泛 AI 视觉。

## 2. 设计方向

建议采用“Policy Journey Timeline”的门户概念：

用户滚动页面时，中央或右侧保留一个固定的签证申请工作流场景。随着滚动推进，画面从“建立申请事实”逐步切换到“政策问答”“材料清单”“证据核验”“提交前复核”。左侧或前景文案同步变化，解释系统在当前阶段提供的帮助。

整体风格：

- 色彩：沿用现有设计系统的 warm off-white、green、blue、gold、red。避免紫色渐变、玻璃卡片和过度科技感。
- 字体：标题使用 `Fraunces` 或现有 display serif，正文使用 `IBM Plex Sans` 或当前 UI 字体。门户页可以比工作台更有品牌感，但仍要保持专业。
- 形状：使用 8px 或更小圆角，强调文档、引用、清单、路径节点的结构感。
- 动效：滚动进度、视差、节点连线、卡片状态变化、数字计数和引用高亮。
- 粒子：低密度、语义化、可关闭或在低性能设备上降级。

## 3. 页面信息架构

### 3.1 顶部导航

目的：提供品牌识别和进入工作台的稳定入口。

结构：

- 左侧：Veridex / UK Visa Evidence Assistant。
- 中间：How it works、Routes、Reliability、Workspace。
- 右侧：Ask a question、Enter workspace。

交互：

- 顶部导航在首屏透明或半透明，滚动后变为实色浅色背景。
- 移动端折叠为简洁菜单，不遮挡滚动主叙事。

### 3.2 首屏 Hero

目的：立即说明产品价值，并建立“签证流程助手”的第一印象。

主标题建议：

> UK visa evidence, policy answers, and review in one guided workspace.

副标题建议：

> Veridex helps applicants turn route facts, GOV.UK policy references, and required materials into a structured case workspace.

视觉：

- 背景为温暖纸面色。
- 主视觉不是传统 dashboard 截图，而是一个“申请流程轨道”：case facts、policy source、evidence checklist、reliability review 四类节点沿纵向路径排布。
- 少量粒子在节点之间移动，表现信息从事实到证据再到复核的流动。

首屏操作：

- Primary：Start your case。
- Secondary：Ask a visa question。

注意：

- 首屏不应堆太多功能卡片。
- 主标题不要过大到像纯营销落地页，应该保留工作型产品的克制感。

### 3.3 滚动叙事区

这是门户页的核心。建议使用 5 个阶段，每个阶段占 80-100vh。右侧或中央固定一个“系统工作台模型”，左侧阶段文案随滚动切换。

阶段 1：Understand the route

- 用户提供签证路径、地点、申请历史、资金、家属、时间线。
- 系统帮助：把模糊问题转成结构化申请事实。
- 视觉变化：空白 case file 被填充，route chip、deadline、missing facts 出现。

阶段 2：Ask policy questions

- 用户提问，例如资金证明、家属随行、工作签 sponsor 要求。
- 系统帮助：用 GOV.UK 来源回答，并区分已知事实、假设和缺失信息。
- 视觉变化：政策引用线连接到答案段落，蓝色 citation markers 高亮。

阶段 3：Build the evidence list

- 系统把要求转成材料清单。
- 系统帮助：标记 Ready、Missing、Review，并给出下一步。
- 视觉变化：材料行逐步进入清单，状态从 gold/red 转为 green。

阶段 4：Check reliability

- 系统检查答案的 citation coverage、unsupported claims、freshness、missing facts。
- 系统帮助：告诉用户哪些结论可依赖，哪些需要补充证据或重新确认。
- 视觉变化：复核面板扫描答案，风险项用红色小范围提示，不大面积渲染红色。

阶段 5：Enter workspace

- 用户从门户叙事进入完整工作台。
- 系统帮助：把前面阶段串联到 Overview、Assistant、Materials、Policy、Review。
- 视觉变化：流程模型收束为真实工作台入口，CTA 固定出现。

## 4. 动效设计

### 4.1 Apple 式滚动效果的可落地版本

推荐使用以下组合：

- `position: sticky` 固定主视觉区域。
- `IntersectionObserver` 或 scroll progress 计算当前阶段。
- CSS custom properties 驱动位移、透明度、模糊和缩放。
- React state 只记录当前阶段，不在每个 scroll tick 频繁 setState。
- 对高频动画使用 CSS transform 和 opacity，避免 layout/reflow。

若后续引入动画库，优先考虑：

- CSS + IntersectionObserver：最轻，足够实现首版。
- Framer Motion / Motion：适合更复杂的滚动阶段过渡，但会增加依赖和 bundle。
- Canvas 粒子：只用于背景或连线层，不承载核心内容。

### 4.2 粒子效果边界

粒子不做“背景装饰”，而做“流程语义”：

- 绿色粒子：已验证材料或完成状态。
- 蓝色粒子：政策来源和引用。
- 金色粒子：待补充信息或 pending evidence。
- 红色粒子：仅用于短暂风险提示，低频出现。

粒子行为：

- 沿流程路径移动，而不是随机漂浮。
- 鼠标移动时产生轻微视差，不能追逐鼠标形成干扰。
- 当前阶段激活时，相关粒子密度增加。
- `prefers-reduced-motion: reduce` 下关闭粒子运动，保留静态节点。

技术建议：

- 首版使用 CSS radial-gradient + transform 伪粒子，降低实现成本。
- 如果需要更细腻的效果，再用 `<canvas>` 独立组件实现，并限制粒子数在桌面 80-140、移动端 24-48。
- 不建议使用 Three.js；该页面不需要 3D，成本和性能风险偏高。

## 5. 组件结构建议

可在现有 `apps/frontend/src/views/landing` 下重构：

```text
apps/frontend/src/views/landing/
  LandingView.tsx
  components/
    LandingNav.tsx
    HeroSection.tsx
    JourneyScroller.tsx
    JourneyStageCopy.tsx
    JourneyVisual.tsx
    ParticleFlow.tsx
    RouteTiles.tsx
    ReliabilityPreview.tsx
    WorkspaceCTA.tsx
  landing.types.ts
  landingContent.ts
  landing.css
```

职责：

- `LandingView.tsx`：页面装配，不承载大量 UI 细节。
- `landingContent.ts`：集中维护签证阶段、CTA、route 文案。
- `JourneyScroller.tsx`：负责滚动阶段检测和 sticky 布局。
- `JourneyVisual.tsx`：根据当前阶段渲染同一个视觉模型的不同状态。
- `ParticleFlow.tsx`：独立控制粒子层，可降级、可关闭。

## 6. 内容结构草案

```ts
type JourneyStage = {
  id: 'facts' | 'policy' | 'evidence' | 'review' | 'workspace'
  eyebrow: string
  title: string
  body: string
  bullets: string[]
  visualState: {
    activePanel: 'case-file' | 'citations' | 'checklist' | 'audit' | 'workspace'
    particleMode: 'facts' | 'sources' | 'evidence' | 'risk' | 'complete'
  }
}
```

示例阶段内容：

```ts
export const journeyStages: JourneyStage[] = [
  {
    id: 'facts',
    eyebrow: 'Step 01',
    title: 'Turn a visa question into case facts.',
    body: 'Capture the route, timeline, location, dependants, funds, and missing information before the assistant answers.',
    bullets: ['Route context', 'Missing facts', 'Deadline awareness'],
    visualState: { activePanel: 'case-file', particleMode: 'facts' },
  },
  {
    id: 'policy',
    eyebrow: 'Step 02',
    title: 'Answer with policy sources attached.',
    body: 'Responses stay grounded in policy references, with assumptions separated from cited claims.',
    bullets: ['GOV.UK source tracking', 'Citation markers', 'Assumption checks'],
    visualState: { activePanel: 'citations', particleMode: 'sources' },
  },
]
```

## 7. 页面模块顺序

建议最终门户页从上到下为：

1. Sticky navigation。
2. Hero：品牌价值、主 CTA、流程主视觉。
3. Journey scroller：五阶段滚动叙事。
4. Route support：Student、Skilled Worker、Family、Visitor 等 route tiles。
5. Reliability section：解释 citation coverage、unsupported claims、freshness。
6. Workspace preview：展示进入工作台后的 Overview、Assistant、Materials、Policy、Review。
7. Final CTA：Start your case / Ask a question。
8. Footer：免责声明，说明 Veridex 不是 Home Office 或 GOV.UK 官方服务。

## 8. 响应式方案

桌面端：

- 双栏结构，左侧文字，右侧 sticky visual。
- Journey visual 高度约 `min(720px, calc(100vh - 140px))`。
- 鼠标移动只影响视觉层的轻微视差。

平板端：

- 仍保留 sticky visual，但降低粒子数量。
- 文案与视觉间距收紧。

移动端：

- 不使用复杂 sticky 长卷轴。
- 每个阶段变成独立纵向 section。
- 粒子层静态化或关闭。
- CTA 固定在自然阅读流中，不使用遮挡底部内容的 floating bar。

## 9. 可访问性与性能要求

必须满足：

- 所有核心内容必须是 HTML 文本，不依赖 canvas 才能读懂。
- 动效不影响键盘导航。
- `prefers-reduced-motion` 下关闭滚动动画、粒子移动和长距离视差。
- 粒子层设置 `aria-hidden="true"`。
- 对比度符合 WCAG AA。
- 页面首屏不应依赖大型视频。
- 不使用自动播放音频或强制全屏滚动劫持。

性能预算：

- Landing 页新增 JS 尽量控制在 40KB gzip 以内。
- 粒子 canvas 每帧计算不超过 150 个对象。
- 避免 scroll 事件中直接触发布局读取和 React 频繁渲染。
- 图片资源使用 WebP/AVIF，提供明确尺寸，避免 CLS。

## 10. 风险评估

风险 1：过度 Apple 化导致可信度下降。

处理：保留 Apple 式叙事节奏，但视觉语言继续使用 Veridex 的政策、证据、清单、引用系统。

风险 2：粒子效果变成泛 AI 装饰。

处理：粒子必须和流程节点、引用、材料状态绑定；没有语义的粒子不放。

风险 3：滚动动画影响移动端体验。

处理：移动端降级为普通分段叙事，保留清晰内容和轻量过渡。

风险 4：实现复杂度过高。

处理：首版用 CSS + IntersectionObserver；只有在首版效果不足时再引入 Motion 或 canvas。

风险 5：营销页和工作台风格割裂。

处理：门户页沿用现有色彩、字体、8px 圆角、材料状态和 citation markers，让进入工作台的过渡自然。

## 11. 分阶段实施计划

第一阶段：结构重构

- 拆分 `LandingView.tsx`。
- 建立 `landingContent.ts`。
- 完成 Hero、导航、Route tiles、Footer。

第二阶段：滚动叙事

- 实现 `JourneyScroller` 和 5 个阶段。
- 使用 sticky visual 和阶段状态切换。
- 添加基础视差和引用线动画。

第三阶段：粒子与精修

- 实现 `ParticleFlow`。
- 加入鼠标轻微视差。
- 支持 `prefers-reduced-motion` 降级。

第四阶段：验证

- 跑 `npm run build`。
- 在桌面、平板、移动视口检查文字是否溢出、动画是否遮挡内容。
- 检查低性能模式和 reduced motion。

## 12. 最终验收标准

门户页完成后应满足：

- 用户不滚动也能明白 Veridex 的核心价值。
- 用户滚动后能理解系统在签证流程各阶段提供的帮助。
- 动效增强理解，而不是抢走注意力。
- 粒子效果有流程语义，不是装饰性背景。
- 页面风格与 `apps/frontend/doc/design/frontend-style-guide.md` 保持一致。
- 移动端可完整阅读，无文字遮挡、按钮挤压或横向滚动。
- 进入 `/workspace/overview` 和 `/workspace/assistant` 的路径清晰。
