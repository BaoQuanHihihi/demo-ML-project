import { SectionCard } from '@/components/SectionCard'
import { formatNumber } from '@/features/predict/format'
import type { ReportResponse } from './types'

const TITLE = 'Cấu hình Logistic regression đang chạy'

/** Tiền xử lý và siêu tham số của đúng model demo đang chạy. */
export function TrainingInfo({ report }: { readonly report: ReportResponse }) {
  const { training, headline, meta } = report
  const rows: readonly (readonly [string, string])[] = [
    ['Tiền xử lý', `${training.input_transform} cả ${headline.n_features} đặc trưng → StandardScaler`],
    ['Bộ phân lớp', `softmax ${meta.class_names.length} lớp, phạt L2 với C = ${training.C}`],
    ['Bộ giải', `${training.solver}, hội tụ sau ${formatNumber(training.n_iter)} vòng (tối đa ${formatNumber(training.max_iter)})`],
    ['Dữ liệu huấn luyện', `${formatNumber(meta.n_train_rows)} dòng, không dùng trọng số lớp`],
  ]
  const seedNote = training.seeds_identical
    ? `Bộ giải ${training.solver} tất định nên ${headline.n_seeds} seed cho ra cùng một kết quả; demo chạy seed ${meta.deployed_seed}.`
    : `Demo chạy seed ${meta.deployed_seed}, một trong ${headline.n_seeds} lần huấn luyện.`
  return (
    <SectionCard title={TITLE} note={seedNote}>
      <dl className="grid grid-cols-[12rem_1fr] gap-x-4 gap-y-2 text-base">
        {rows.map(([term, value]) => (
          <div key={term} className="contents">
            <dt className="text-muted-foreground">{term}</dt>
            <dd className="font-medium tabular-nums">{value}</dd>
          </div>
        ))}
      </dl>
    </SectionCard>
  )
}
