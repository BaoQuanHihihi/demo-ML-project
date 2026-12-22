import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { CLASS_NAMES, type ClassName } from '@/lib/classColors'
import type { RowFilters } from './table'
import type { BatchRow } from './types'

const ANY_CLASS = 'any'

interface ResultsFiltersProps {
  readonly rows: readonly BatchRow[]
  readonly hasLabels: boolean
  readonly filters: RowFilters
  readonly onChange: (filters: RowFilters) => void
}

/** Lọc theo lớp dự đoán (chỉ các lớp có trong file) và, khi có nhãn, "chỉ dòng sai". */
export function ResultsFilters({ rows, hasLabels, filters, onChange }: ResultsFiltersProps) {
  const present = new Set(rows.map((row) => row.pred_class))

  return (
    <>
      <div className="flex items-center gap-2">
        <Label htmlFor="pred-class-filter" className="text-base">
          Lớp dự đoán
        </Label>
        <Select
          value={filters.predClass ?? ANY_CLASS}
          onValueChange={(value) =>
            onChange({ ...filters, predClass: value === ANY_CLASS ? null : (value as ClassName) })
          }
        >
          <SelectTrigger id="pred-class-filter" className="w-44 bg-card text-base data-[size=default]:h-9">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ANY_CLASS}>Mọi lớp</SelectItem>
            {CLASS_NAMES.filter((name) => present.has(name)).map((name) => (
              <SelectItem key={name} value={name}>
                {name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>
      {hasLabels && (
        <label className="flex items-center gap-2 text-base">
          <input
            type="checkbox"
            className="size-4"
            checked={filters.onlyWrong}
            onChange={(event) => onChange({ ...filters, onlyWrong: event.target.checked })}
          />
          Chỉ dòng sai
        </label>
      )}
    </>
  )
}
