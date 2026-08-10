import type { DialogueTurn } from '../portal.types'

export const DIALOGUE_SEQUENCE: DialogueTurn[] = [
  {
    speaker: 'ai',
    text: '你好！我是 UKVisaCompass 的 AI 签证助手。让我帮你理清英国签证的下一步。首先——你目前持有哪个国家的护照？',
    options: ['中国', '印度', '美国', '尼日利亚', '其他'],
  },
  {
    speaker: 'user',
    text: '中国',
  },
  {
    speaker: 'ai',
    text: '明白了。你计划前往英国的主要目的是什么？不同的签证路线对应不同的要求。',
    options: ['学习 (Student)', '工作 (Skilled Worker)', '家庭团聚 (Family)', '短期访问 (Visitor)'],
  },
  {
    speaker: 'user',
    text: '学习 (Student)',
  },
  {
    speaker: 'ai',
    text: '好的，学生签证。你已经有学校的 CAS (Confirmation of Acceptance for Studies) 了吗？这是申请学生签证的必要文件。',
    options: ['已有 CAS', '还在等学校发 CAS', '还没开始申请学校'],
  },
  {
    speaker: 'user',
    text: '已有 CAS',
  },
  {
    speaker: 'ai',
    text: '很好，这是最关键的一步！根据 GOV.UK 最新指南，学生签证还需要准备：资金证明、英语能力证明、TB 检测报告（如适用）。我先帮你整理这些信息。',
  },
]
