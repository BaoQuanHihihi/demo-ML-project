import type { ReactNode } from 'react'

interface ResultSectionProps {
  readonly title: string
  readonly children: ReactNode
}

/** Một phần của kết quả. Khung và vạch ngăn do nơi chứa quyết định (thẻ kết quả, hộp thoại chi tiết). */
export function ResultSection({ title, children }: ResultSectionProps) {
  return (
    <section className="flex flex-col gap-3 px-4 pt-4 pb-5">
      <h3 className="text-lg leading-snug font-medium">{title}</h3>
      {children}
    </section>
  )
}
