import { Check } from 'lucide-react'
import { cn } from '@/lib/utils'

const STEPS = [
  { title: 'Nạp một mẫu', hint: 'Dùng một trong ba nút ở khung bên trái, hoặc tự nhập 33 trường.' },
  { title: 'Bấm Phân loại', hint: 'Nút luôn nằm ở cuối form.' },
  {
    title: 'Đọc kết quả tại đây',
    hint: 'Lớp dự đoán và độ tin cậy, xác suất 10 lớp, giá trị nProbe được sửa, và vì sao mô hình chọn lớp đó.',
  },
] as const

/** Hướng dẫn bước tiếp theo khi chưa phân loại lần nào; bước đang chờ được tô nổi. */
export function EmptyResult({ hasInput }: { readonly hasInput: boolean }) {
  const current = hasInput ? 1 : 0
  return (
    <div className="flex flex-1 flex-col justify-center gap-6 px-10 py-8">
      <h2 className="text-2xl font-semibold tracking-tight">Chưa có kết quả</h2>
      <ol aria-label="Các bước" className="flex flex-col gap-5">
        {STEPS.map((step, index) => {
          const isCurrent = index === current
          const isDone = index < current
          return (
            <li key={step.title} aria-current={isCurrent ? 'step' : undefined} className="flex gap-4">
              <span
                aria-hidden
                className={cn(
                  'grid size-9 shrink-0 place-items-center rounded-full bg-secondary text-base font-semibold text-secondary-foreground',
                  isCurrent && 'bg-primary text-primary-foreground',
                )}
              >
                {isDone ? <Check className="size-5" /> : index + 1}
              </span>
              <div className="flex max-w-[26rem] flex-col gap-0.5 pt-1">
                <span className={cn('text-lg leading-snug', isCurrent ? 'font-semibold' : 'font-medium')}>
                  {step.title}
                </span>
                <span className="text-base text-muted-foreground">{step.hint}</span>
              </div>
            </li>
          )
        })}
      </ol>
    </div>
  )
}
