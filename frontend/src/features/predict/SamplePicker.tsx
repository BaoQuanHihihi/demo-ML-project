import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'
import { ErrorAlert } from '@/components/ErrorAlert'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { ApiError } from '@/lib/api'
import { CLASS_NAMES, type ClassName } from '@/lib/classColors'
import type { SampleQuery } from './formState'
import { fetchSample } from './predictApi'
import type { SampleResponse } from './types'

const ANY_CLASS = 'any'

interface SamplePickerProps {
  readonly onSample: (sample: SampleResponse) => void
}

export function SamplePicker({ onSample }: SamplePickerProps) {
  const [cls, setCls] = useState<ClassName | typeof ANY_CLASS>(ANY_CLASS)
  const [lastQuery, setLastQuery] = useState<SampleQuery>({})

  const sample = useMutation({
    mutationFn: fetchSample,
    onSuccess: onSample,
  })

  const classFilter = cls === ANY_CLASS ? undefined : cls
  const notFound = sample.error instanceof ApiError && sample.error.status === 404

  function request(query: SampleQuery) {
    setLastQuery(query)
    sample.mutate(query)
  }

  return (
    <Card className="gap-3">
      <CardHeader className="flex items-center justify-between gap-3">
        <CardTitle className="text-lg">Nạp dữ liệu từ tập test</CardTitle>
        <div className="flex items-center gap-2.5">
          <Label htmlFor="sample-class" className="text-base whitespace-nowrap">
            Lớp thật
          </Label>
          <Select value={cls} onValueChange={(value) => setCls(value as ClassName | typeof ANY_CLASS)}>
            <SelectTrigger id="sample-class" className="w-36 text-base">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value={ANY_CLASS}>Mọi lớp</SelectItem>
              {CLASS_NAMES.map((name) => (
                <SelectItem key={name} value={name}>
                  {name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </CardHeader>
      <CardContent className="flex flex-col gap-2.5">
        <div className="flex flex-wrap gap-2">
          <Button
            disabled={classFilter === undefined || sample.isPending}
            onClick={() => request({ cls: classFilter })}
          >
            {classFilter ? `Mẫu lớp ${classFilter}` : 'Mẫu theo lớp'}
          </Button>
          <Button
            variant="secondary"
            disabled={sample.isPending}
            onClick={() => request({ cls: classFilter, misclassified: true })}
          >
            Mẫu bị phân loại sai
          </Button>
          <Button variant="secondary" disabled={sample.isPending} onClick={() => request({})}>
            Mẫu ngẫu nhiên
          </Button>
        </div>
        <p className="text-sm text-muted-foreground">
          Mẫu bị phân loại sai lọc theo lớp thật đã chọn.
        </p>
        {notFound && (
          <p role="status" className="text-base text-muted-foreground">
            Không có mẫu thỏa điều kiện.
          </p>
        )}
        {sample.isError && !notFound && (
          <ErrorAlert error={sample.error} onRetry={() => sample.mutate(lastQuery)} />
        )}
      </CardContent>
    </Card>
  )
}
