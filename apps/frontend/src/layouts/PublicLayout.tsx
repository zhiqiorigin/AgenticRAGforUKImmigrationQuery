import { Outlet } from 'react-router-dom'

export function PublicLayout() {
  return (
    <main className="h-screen min-h-0 overflow-y-auto bg-[#f6f8fa] text-[#102033]">
      <Outlet />
    </main>
  )
}
