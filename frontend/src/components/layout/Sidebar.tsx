import { NavLink } from 'react-router-dom'
import { cn } from '@/lib/utils'
import { MODEL_LABEL } from './model'
import { NAV_ITEMS } from './nav'

export function Sidebar() {
  return (
    <aside className="flex w-64 shrink-0 flex-col border-r bg-sidebar text-sidebar-foreground">
      <div className="px-5 py-5 text-lg font-semibold">◆ NetFlow IDS</div>
      <nav aria-label="Điều hướng chính" className="flex flex-1 flex-col gap-1 px-3">
        {NAV_ITEMS.map(({ to, label }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              cn(
                'rounded-md px-3 py-2 text-base transition-colors hover:bg-sidebar-accent',
                isActive && 'bg-sidebar-accent font-semibold text-sidebar-accent-foreground',
              )
            }
          >
            {label}
          </NavLink>
        ))}
      </nav>
      <div className="px-5 py-4 text-sm text-muted-foreground">{MODEL_LABEL}</div>
    </aside>
  )
}
