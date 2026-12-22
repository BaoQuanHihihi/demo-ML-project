import { classColor, type ClassName } from '@/lib/classColors'
import { cn } from '@/lib/utils'

interface ClassBadgeProps {
  readonly name: ClassName
  readonly className?: string
}

/** Chấm màu + tên lớp: màu không bao giờ là kênh duy nhất. */
export function ClassBadge({ name, className }: ClassBadgeProps) {
  return (
    <span className={cn('inline-flex items-center gap-2', className)}>
      <span aria-hidden className="size-3 shrink-0 rounded-full" style={{ backgroundColor: classColor(name) }} />
      <span>{name}</span>
    </span>
  )
}
