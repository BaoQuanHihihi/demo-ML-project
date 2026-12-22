import { useLocation } from 'react-router-dom'
import { useHealth } from '@/features/health/useHealth'
import { ApiError } from '@/lib/api'
import { cn } from '@/lib/utils'
import { MODEL_LABEL } from './model'
import { NAV_ITEMS } from './nav'

function ModelStatus() {
  const { data, error, isPending } = useHealth()

  if (isPending) {
    return <span className="text-sm text-muted-foreground">Đang kiểm tra model…</span>
  }

  const ready = data?.model_loaded === true
  const backendDown = error instanceof ApiError && error.code === 'NETWORK_ERROR'

  return (
    <div role="status" className="flex flex-col items-end">
      <span className="flex items-center gap-2 text-base font-medium">
        <span
          aria-hidden
          className={cn('size-3 rounded-full', ready ? 'bg-success' : 'bg-danger')}
        />
        {ready ? MODEL_LABEL : 'Chưa nạp model'}
      </span>
      {!ready && (
        <span className="text-sm text-muted-foreground">
          {backendDown
            ? 'Không kết nối được backend (:8000). Chạy `make dev`.'
            : 'Copy model theo hướng dẫn trong backend/models/README.md'}
        </span>
      )}
    </div>
  )
}

export function Header() {
  const { pathname } = useLocation()
  const title = NAV_ITEMS.find((item) => item.to === pathname)?.label ?? ''

  return (
    <header className="flex items-center justify-between min-h-16 shrink-0 border-b bg-card px-6 py-2">
      <h1 className="text-2xl font-semibold">{title}</h1>
      <ModelStatus />
    </header>
  )
}
