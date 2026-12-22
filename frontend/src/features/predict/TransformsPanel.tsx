import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import type { TransformInfo } from './types'

const TITLE = 'Sửa lỗi nProbe đã áp dụng'

/** Các trường nProbe ghi sai, được sửa trước khi vào model: `giá trị gốc → giá trị model thấy` + lý do. */
export function TransformsPanel({ transforms }: { readonly transforms: readonly TransformInfo[] }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">{TITLE}</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-2">
        <p className="text-sm text-muted-foreground">
          Model nhận đủ 33 đặc trưng của luồng này; chỉ những giá trị nProbe ghi sai (tràn số, rác bộ nhớ) mới được sửa, đúng
          như lúc huấn luyện:
        </p>
        {transforms.length === 0 ? (
          <p className="text-base">Không có trường nào bị đổi giá trị.</p>
        ) : (
          <ul aria-label={TITLE} className="flex flex-col gap-1.5">
            {transforms.map((item) => (
              <li key={`${item.feature}-${item.rule}`} className="flex flex-wrap items-baseline gap-x-3 text-base">
                <code className="font-mono text-[13px] font-medium">{item.feature}</code>
                <span className="tabular-nums">
                  {item.raw_value} → {item.processed_value}
                </span>
                <span className="text-sm text-muted-foreground">{item.reason}</span>
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  )
}
