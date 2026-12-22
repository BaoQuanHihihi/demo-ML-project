import { Outlet, useLocation } from 'react-router-dom'
import { Header } from './Header'
import { Sidebar } from './Sidebar'

export function AppShell() {
  const { pathname } = useLocation()
  return (
    <div className="flex h-screen min-w-[1280px] bg-canvas text-foreground">
      <Sidebar />
      <div className="flex min-w-0 flex-1 flex-col">
        <Header />
        {/* `relative`: chữ `sr-only` (absolute) phải nằm trong vùng cuộn, nếu không cả khung cuộn và header trôi mất.
            `key`: đổi trang thì về đầu, không giữ vị trí cuộn của trang trước. */}
        <main key={pathname} className="relative flex-1 overflow-auto p-6">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
