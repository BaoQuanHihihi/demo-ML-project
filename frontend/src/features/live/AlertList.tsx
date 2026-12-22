import { memo, useState, type FocusEvent } from 'react'
import { ClassBadge } from '@/components/ClassBadge'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { formatPercent } from '@/features/predict/format'
import type { LiveFlow } from './types'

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
        className="grid w-full grid-cols-[5rem_1fr_3.5rem_7.5rem] items-center gap-2 rounded-md px-2 py-1 text-left text-base hover:bg-muted"
      >
        <span className="text-sm text-muted-foreground tabular-nums">{TIME.format(new Date(alert.ts))}</span>
        <ClassBadge name={alert.pred_class} />
        <span className="text-right tabular-nums">{formatPercent(alert.confidence)}</span>
        <span className={correct ? 'text-green-700' : 'text-red-700'}>
          {correct ? '✓ Đúng' : `✗ ${alert.true_class}`}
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
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">Cảnh báo mới nhất</CardTitle>
        <p className="text-sm text-muted-foreground">
          {isHeld ? 'Đang giữ danh sách để bạn bấm' : '✓ / ✗ so với nhãn thật · bấm để xem chi tiết'}
        </p>
      </CardHeader>
      <CardContent>
        {shown.length === 0 ? (
          <p className="h-36 text-base text-muted-foreground">Chưa có cảnh báo.</p>
        ) : (
          <ul
            aria-label="Cảnh báo mới nhất"
            className="h-36 overflow-y-auto"
            {...handlers}
          >
            {shown.map((alert) => (
              <AlertRow key={alert.id} alert={alert} onSelect={onSelect} />
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  )
}
