import type { ReactNode } from 'react'

interface DataTableProps {
  readonly label: string
  /** Các ô `th` của hàng tiêu đề. */
  readonly head: ReactNode
  readonly children: ReactNode
}

/** Bảng số liệu trải hết bề ngang thẻ; dải tiêu đề giống danh sách cảnh báo ở trang Giám sát. */
export function DataTable({ label, head, children }: DataTableProps) {
  return (
    // Bảng đứng cuối thẻ thì chạm đáy thẻ, không để lại dải trắng dưới hàng cuối.
    <div className="-mx-(--card-spacing) last:-mb-(--card-spacing) last:[&_tbody>tr:last-child]:border-0">
      <table
        aria-label={label}
        className="w-full border-collapse text-base tabular-nums [&_tr>*]:px-2 [&_tr>*:first-child]:pl-4 [&_tr>*:last-child]:pr-4"
      >
        <thead>
          <tr className="border-y bg-muted text-left text-sm text-muted-foreground [&>th]:py-2 [&>th]:font-medium">
            {head}
          </tr>
        </thead>
        <tbody className="[&>tr]:border-b">{children}</tbody>
      </table>
    </div>
  )
}
