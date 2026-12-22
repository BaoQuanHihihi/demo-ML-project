import { Check, X } from 'lucide-react'
import { memo, useState, type FocusEvent } from 'react'
import { ClassBadge } from '@/components/ClassBadge'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { formatPercent } from '@/features/predict/format'
import { cn } from '@/lib/utils'
import type { LiveFlow } from './types'

const COLUMNS = 'grid grid-cols-[3.75rem_minmax(0,1fr)_3.5rem_7.125rem] items-center gap-1.5 px-3.5'

const TIME = new Intl.DateTimeFormat('en-GB', { timeStyle: 'medium' })

interface AlertRowProps {
  readonly alert: LiveFlow
  readonly onSelect: (alert: LiveFlow) => void
}

const AlertRow = memo(function AlertRow({ alert, onSelect }: AlertRowProps) {
  const correct = alert.pred_class === alert.true_class
  return (
    <li>
      <button
        type="button"
        onClick={() => onSelect(alert)}
        className={cn(
          COLUMNS,
          'w-full py-1.5 text-left text-base outline-none hover:bg-accent focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-inset',
        )}
      >
        <span className="text-sm text-muted-foreground tabular-nums">{TIME.format(new Date(alert.ts))}</span>
        <ClassBadge name={alert.pred_class} />
        <span className="text-right tabular-nums">{formatPercent(alert.confidence)}</span>
        <span className={cn('flex items-center gap-1.5', correct ? 'text-success' : 'font-medium text-danger')}>
          {correct ? <Check aria-hidden className="size-4 shrink-0" /> : <X aria-hidden className="size-4 shrink-0" />}
          {correct ? 'Đúng' : alert.true_class}
        </span>
      </button>
    </li>
  )
})

interface Hold<T> {
  readonly hover: boolean
  readonly focus: boolean
  /** Ảnh chụp đang hiện; `null` khi không rê chuột lẫn focus. */
  readonly held: { readonly value: T } | null
}

const IDLE = { hover: false, focus: false, held: null }

/** Đứng yên khi rê chuột hoặc đang focus: ở tốc độ cao, dòng trôi quá nhanh để bấm trúng. */
function useHeldWhileActive<T>(value: readonly T[]) {
  const [state, setState] = useState<Hold<readonly T[]>>(IDLE)
  // Dữ liệu bị xóa (đặt lại, đổi chế độ): bỏ ảnh chụp cũ. Danh sách biến mất nên không còn sự kiện rời/blur.
  if (value.length === 0 && state !== IDLE) setState(IDLE)

  function set(source: 'hover' | 'focus', active: boolean) {
    setState((current) => {
      const next = { ...current, [source]: active }
      const held = next.hover || next.focus ? (current.held ?? { value }) : null
      return { ...next, held }
    })
  }

  return {
    shown: state.held && value.length > 0 ? state.held.value : value,
    isHeld: state.held !== null,
    handlers: {
      onPointerEnter: () => set('hover', true),
      onPointerLeave: () => set('hover', false),
      onFocus: () => set('focus', true),
      onBlur: (event: FocusEvent) => {
        // Tab giữa hai dòng không phải là rời danh sách.
        if (!event.currentTarget.contains(event.relatedTarget)) set('focus', false)
      },
    },
  }
}

interface AlertListProps {
  readonly alerts: readonly LiveFlow[]
  readonly onSelect: (alert: LiveFlow) => void
}

export function AlertList({ alerts, onSelect }: AlertListProps) {
  const { shown, isHeld, handlers } = useHeldWhileActive(alerts)
  return (
    <Card className="min-h-0 gap-0 py-0">
      <CardHeader className="border-b px-3.5 py-3 [.border-b]:pb-3">
        <CardTitle className="text-lg">Cảnh báo mới nhất</CardTitle>
        <p className="text-sm text-muted-foreground">
          {isHeld ? 'Đang giữ danh sách để bạn bấm' : 'Bấm một dòng để xem vì sao'}
        </p>
      </CardHeader>
      {shown.length === 0 ? (
        <CardContent className="grid flex-1 place-items-center text-center text-base text-muted-foreground">
          Chưa có cảnh báo.
        </CardContent>
      ) : (
        <>
          <div aria-hidden className={cn(COLUMNS, 'border-b bg-muted py-1.5 text-sm text-muted-foreground')}>
            <span>Giờ</span>
            <span>Dự đoán</span>
            <span className="text-right">Tin cậy</span>
            <span>Nhãn thật</span>
          </div>
          <ul aria-label="Cảnh báo mới nhất" className="min-h-0 flex-1 divide-y overflow-y-auto" {...handlers}>
            {shown.map((alert) => (
              <AlertRow key={alert.id} alert={alert} onSelect={onSelect} />
            ))}
          </ul>
        </>
      )}
    </Card>
  )
}
