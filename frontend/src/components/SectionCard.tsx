import type { ReactNode } from 'react'
import { Card, CardContent, CardHeader } from '@/components/ui/card'

interface SectionCardProps {
  readonly title: string
  /** Điều khiển đặt cùng hàng với tiêu đề (bộ lọc, nút). */
  readonly action?: ReactNode
  /** Chú thích nguồn số liệu / cách đọc, nằm ngay dưới nội dung. */
  readonly note?: ReactNode
  readonly children: ReactNode
}

/** Một khối của trang Kết quả và Phân tích hàng loạt: cùng kiểu tiêu đề và chú thích. */
export function SectionCard({ title, action, note, children }: SectionCardProps) {
  return (
    <Card>
      <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-x-4 gap-y-2">
        <h2 className="text-lg leading-snug font-medium">{title}</h2>
        {action}
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        {children}
        {note && <p className="max-w-[80ch] text-sm text-muted-foreground">{note}</p>}
      </CardContent>
    </Card>
  )
}
