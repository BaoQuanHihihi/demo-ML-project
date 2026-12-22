import { ResultSection } from './ResultSection'
import type { TransformInfo } from './types'

const TITLE = 'Sửa lỗi nProbe đã áp dụng'

/** Các trường nProbe ghi sai, được sửa trước khi vào model: `giá trị gốc → giá trị model thấy` + lý do. */
export function TransformsPanel({ transforms }: { readonly transforms: readonly TransformInfo[] }) {
  return (
    <ResultSection title={TITLE}>
      {transforms.length === 0 ? (
        <p className="text-base">Không có trường nào bị đổi giá trị.</p>
      ) : (
        <ul aria-label={TITLE} className="flex flex-col gap-2.5">
          {transforms.map((item) => (
            <li key={`${item.feature}-${item.rule}`} className="flex flex-wrap items-baseline gap-x-3 text-base">
              <code className="font-mono text-sm font-medium">{item.feature}</code>
              <span className="ml-auto font-semibold tabular-nums">
                {item.raw_value} → {item.processed_value}
              </span>
              <span className="w-full text-sm text-muted-foreground">{item.reason}</span>
            </li>
          ))}
        </ul>
      )}
      <p className="text-sm text-muted-foreground">
        Model nhận đủ 33 đặc trưng của luồng này; chỉ những giá trị nProbe ghi sai (tràn số, rác bộ nhớ) mới được sửa, đúng
        như lúc huấn luyện.
      </p>
    </ResultSection>
  )
}
