import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { cn } from '@/lib/utils'
import { formatScore } from './score'
import type { ReportResponse } from './types'

const TITLE = 'Kết quả từng seed'

/** Các lần huấn luyện LightGBM cùng cấu hình, khác seed; dòng đậm là model demo đang chạy. */
export function SeedTable({ report }: { readonly report: ReportResponse }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">{TITLE}</CardTitle>
      </CardHeader>
      <CardContent>
        <table aria-label={TITLE} className="w-full text-base tabular-nums">
          <thead>
            <tr className="border-b text-left text-muted-foreground">
              <th scope="col" className="py-2 font-medium">Seed</th>
              <th scope="col" className="py-2 text-right font-medium">Số vòng boosting</th>
              <th scope="col" className="py-2 text-right font-medium">Macro-F1 (val)</th>
              <th scope="col" className="py-2 text-right font-medium">Macro-F1 (test)</th>
            </tr>
          </thead>
          <tbody>
            {report.seeds.map((item) => (
              <tr key={item.seed} className={cn('border-b last:border-0', item.deployed && 'font-semibold')}>
                <th scope="row" className={cn('py-2 text-left', !item.deployed && 'font-normal')}>
                  {item.seed}
                  {item.deployed && ' (đang chạy)'}
                </th>
                <td className="py-2 text-right">{item.best_iteration}</td>
                <td className="py-2 text-right">{formatScore(item.val_macro_f1)}</td>
                <td className="py-2 text-right">{formatScore(item.test_macro_f1)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </CardContent>
    </Card>
  )
}
