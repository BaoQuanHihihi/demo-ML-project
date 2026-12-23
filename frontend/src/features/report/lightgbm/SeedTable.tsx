import { DataTable } from '@/components/DataTable'
import { SectionCard } from '@/components/SectionCard'
import { cn } from '@/lib/utils'
import { formatScore } from '../score'
import type { LightGbmReport } from './types'

const TITLE = 'Kết quả từng seed'

/** Các lần huấn luyện LightGBM cùng cấu hình, khác seed; dòng đậm là model demo đang chạy. */
export function SeedTable({ report }: { readonly report: LightGbmReport }) {
  return (
    <SectionCard title={TITLE}>
      <DataTable
        label={TITLE}
        head={
          <>
            <th scope="col">Seed</th>
            <th scope="col" className="text-right">Số vòng boosting</th>
            <th scope="col" className="text-right">Macro-F1 (val)</th>
            <th scope="col" className="text-right">Macro-F1 (test)</th>
          </>
        }
      >
        {report.seeds.map((item) => (
          <tr key={item.seed} className={cn(item.deployed && 'bg-accent font-semibold')}>
            <th scope="row" className={cn('py-2 text-left', !item.deployed && 'font-normal')}>
              {item.seed}
              {item.deployed && ' (đang chạy)'}
            </th>
            <td className="py-2 text-right">{item.best_iteration}</td>
            <td className="py-2 text-right">{formatScore(item.val_macro_f1)}</td>
            <td className="py-2 text-right">{formatScore(item.test_macro_f1)}</td>
          </tr>
        ))}
      </DataTable>
    </SectionCard>
  )
}
