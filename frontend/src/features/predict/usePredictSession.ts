import { useMutation } from '@tanstack/react-query'
import { useReducer, useState } from 'react'
import { ApiError } from '@/lib/api'
import type { ClassName } from '@/lib/classColors'
import { buildPayload, emptyFormState, formReducer, mapServerErrors } from './formState'
import { postPredict } from './predictApi'
import type { FormOrigin, PredictResponse, SampleResponse } from './types'

interface Attempt {
  readonly features: Readonly<Record<string, number>>
  readonly origin: FormOrigin
  readonly explainClass: ClassName | null
}

export interface PredictResult {
  readonly response: PredictResponse
  /** Nguồn và đặc trưng của lần gửi — độc lập với những gì người dùng sửa trên form sau đó. */
  readonly origin: FormOrigin
  readonly features: Readonly<Record<string, number>>
}

function without(errors: Readonly<Record<string, string>>, name: string): Record<string, string> {
  const { [name]: _removed, ...rest } = errors
  return rest
}

/** 422 nêu được trường sai: đã hiện ngay tại ô nhập, không phải lỗi của cả yêu cầu. */
function isFieldValidationError(error: unknown): boolean {
  return error instanceof ApiError && error.status === 422 && Object.keys(mapServerErrors(error.details)).length > 0
}

/** Trạng thái của trang Phân loại: form, lỗi từng trường, kết quả gần nhất. */
export function usePredictSession(featureNames: readonly string[]) {
  const [form, dispatch] = useReducer(formReducer, featureNames, emptyFormState)
  const [fieldErrors, setFieldErrors] = useState<Readonly<Record<string, string>>>({})
  const [result, setResult] = useState<PredictResult | null>(null)
  const [lastAttempt, setLastAttempt] = useState<Attempt | null>(null)
  const mutation = useMutation({ mutationFn: postPredict })

  function run(attempt: Attempt, onValidation: (errors: Record<string, string>) => void) {
    const { features, origin, explainClass } = attempt
    setLastAttempt(attempt)
    mutation.mutate(
      { features, explainClass },
      {
        onSuccess: (response) => setResult({ response, origin, features }),
        onError: (error) => {
          if (error instanceof ApiError && error.status === 422) onValidation(mapServerErrors(error.details))
        },
      },
    )
  }

  return {
    form,
    fieldErrors,
    result,
    isPending: mutation.isPending,
    /** Lỗi không gắn được vào trường nào (mạng, 503, 500…) — hiển thị ở khu kết quả. */
    requestError: mutation.isError && !isFieldValidationError(mutation.error) ? mutation.error : null,
    loadSample(sample: SampleResponse) {
      dispatch({ type: 'load-sample', sample })
      setFieldErrors({})
    },
    edit(name: string, value: string) {
      dispatch({ type: 'edit', name, value })
      setFieldErrors((current) => without(current, name))
    },
    clear() {
      dispatch({ type: 'clear', names: featureNames })
      setFieldErrors({})
    },
    submit() {
      const { features, errors } = buildPayload(form.values)
      if (Object.keys(errors).length > 0) {
        setFieldErrors(errors)
        return
      }
      setFieldErrors({})
      run({ features, origin: form.origin, explainClass: null }, setFieldErrors)
    },
    explainClass(name: ClassName) {
      if (result === null) return
      run({ features: result.features, origin: result.origin, explainClass: name }, () => undefined)
    },
    retry() {
      if (lastAttempt !== null) run(lastAttempt, setFieldErrors)
    },
  }
}

export type PredictSession = ReturnType<typeof usePredictSession>
