import type { DocumentItemData } from '../portal.types'

export const REQUIRED_DOCUMENTS: DocumentItemData[] = [
  { id: 'passport', name: 'Valid Passport', nameZh: '有效护照', status: 'verified', icon: '📄' },
  { id: 'cas', name: 'CAS Confirmation', nameZh: 'CAS 确认函', status: 'verified', icon: '📋' },
  { id: 'financial', name: 'Financial Evidence', nameZh: '资金证明', status: 'warning', icon: '💰' },
  { id: 'english', name: 'English Proficiency', nameZh: '英语成绩单', status: 'uploading', icon: '🎓' },
  { id: 'tb', name: 'TB Test Certificate', nameZh: 'TB 检测报告', status: 'missing', icon: '🏥' },
]
