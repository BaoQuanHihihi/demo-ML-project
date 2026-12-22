import { AlertCircle } from 'lucide-react'
import type { ReactNode } from 'react'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { ApiError } from '@/lib/api'

interface ErrorAlertProps {
  readonly error: unknown
  readonly onRetry?: () => void
  /** Thay câu mô tả mặc định, khi nơi gọi trình bày chi tiết theo cách riêng. */
  readonly description?: string
  /** Chi tiết lỗi, nằm giữa mô tả và nút Thử lại. */
  readonly children?: ReactNode
}

interface ErrorView {
  readonly title: string
  readonly description: string
  readonly retryable: boolean
}

function describe(error: unknown): ErrorView {
  if (error instanceof ApiError) {
    if (error.code === 'NETWORK_ERROR') {
      return {
        title: 'Không kết nối được backend (:8000)',
        description: 'Kiểm tra backend đã chạy chưa (`make dev`) rồi thử lại.',
        retryable: true,
      }
    }
    if (error.status === 503) {
      return {
        title: 'Model chưa được nạp',
        description: 'Copy model theo hướng dẫn trong backend/models/README.md rồi khởi động lại backend.',
        retryable: true,
      }
    }
    return { title: 'Yêu cầu thất bại', description: error.message, retryable: true }
  }
  return { title: 'Đã xảy ra lỗi', description: 'Lỗi không xác định. Thử lại sau.', retryable: true }
}

/** Hiển thị lỗi tải/gọi API theo bảng trạng thái chung của docs/06-ui.md mục 7. */
export function ErrorAlert({ error, onRetry, description, children }: ErrorAlertProps) {
  const view = describe(error)
  return (
    <Alert variant="destructive" className="text-base">
      <AlertCircle />
      <AlertTitle className="text-base">{view.title}</AlertTitle>
      <AlertDescription className="text-base">
        {description ?? view.description}
        {children}
        {onRetry && view.retryable && (
          <div className="mt-2">
            <Button variant="outline" onClick={onRetry}>
              Thử lại
            </Button>
          </div>
        )}
      </AlertDescription>
    </Alert>
  )
}
