export type ApplicationTab = 'profile' | 'steps' | 'materials' | 'proposals' | 'history'

export const APPLICATION_TABS: Array<{
  id: ApplicationTab
  label: string
}> = [
  { id: 'profile', label: '申请流程' },
  { id: 'proposals', label: '待确认变更' },
  { id: 'history', label: '版本记录' },
]
