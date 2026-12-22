import type { FormOrigin, FormValues } from './types'

interface ClassifiedInput {
  readonly origin: FormOrigin
  readonly features: Readonly<Record<string, number>>
}

interface CurrentForm {
  readonly origin: FormOrigin
  readonly values: FormValues
}

/** Mã dòng test của một mẫu còn nguyên; `null` khi nhập tay hoặc đã sửa. */
function intactRowId(origin: FormOrigin): number | null {
  return origin.kind === 'sample' && !origin.edited ? origin.sample.rowId : null
}

/** So theo số, không theo chữ: `10` và `10.0` là một giá trị; ô trống thì khác mọi số. */
function sameInput(values: FormValues, features: ClassifiedInput['features']): boolean {
  return Object.entries(values).every(([name, text]) =>
    text.trim() === '' ? !(name in features) : Number(text) === features[name],
  )
}

/** Câu báo kết quả đang hiện không phải của dữ liệu trên form; `null` khi vẫn khớp. */
export function staleNotice(result: ClassifiedInput, form: CurrentForm): string | null {
  const current = intactRowId(form.origin)
  const classified = intactRowId(result.origin)
  if (sameInput(form.values, result.features) && (current === null || current === classified)) return null
  if (current === null || current === classified) return 'Form đã thay đổi sau lần phân loại này.'
  const owner = classified === null ? 'dữ liệu trước' : `mẫu trước (#${classified})`
  return `Kết quả của ${owner}, chưa phải mẫu #${current}.`
}
