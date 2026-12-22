import { Network } from 'lucide-react'
import { NavLink } from 'react-router-dom'
import { cn } from '@/lib/utils'
import { MODEL_LABEL } from './model'
import { NAV_ITEMS } from './nav'

export function Sidebar() {
  return (
    <aside className="flex w-60 shrink-0 flex-col bg-sidebar text-sidebar-foreground">
      <div className="flex h-16 items-center gap-3 px-5 text-lg font-semibold text-sidebar-accent-foreground">
        <span className="grid size-8 place-items-center rounded-lg bg-sidebar-primary text-sidebar-primary-foreground">
          <Network aria-hidden className="size-5" />
        </span>
        NetFlow IDS
      </div>
      <nav aria-label="Điều hướng chính" className="flex flex-1 flex-col gap-1 px-3 py-3">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              cn(
                'flex items-center gap-3 rounded-lg px-3 py-2.5 text-base outline-none transition-colors',
                'hover:bg-sidebar-accent/60 hover:text-sidebar-accent-foreground focus-visible:ring-2 focus-visible:ring-sidebar-ring',
                isActive && 'bg-sidebar-accent font-semibold text-sidebar-accent-foreground hover:bg-sidebar-accent',
              )
            }
          >
            <Icon aria-hidden className="size-5 shrink-0" />
            {label}
          </NavLink>
        ))}
      </nav>
      <div className="mx-5 border-t border-sidebar-border py-4 text-sm">{MODEL_LABEL}</div>
    </aside>
  )
}
