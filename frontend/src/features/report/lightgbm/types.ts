import type { MeanStd } from '../types'

/** Các phần của report.json LightGBM (backend/data/lightgbm-33/report.json) mà API hiện không trả nữa.
 * Thư mục này đang tạm cất: không trang nào dùng, xem mục "Chuyển lại LightGBM" ở backend/models/README.md. */
export interface LightGbmReport {
  readonly meta: { readonly sources: Readonly<Record<string, string>> }
  readonly comparison: { readonly top_features: readonly string[] }
  readonly k_curve: readonly { readonly k: number; readonly macro_f1: MeanStd }[]
  readonly seeds: readonly {
    readonly seed: number
    readonly best_iteration: number
    readonly val_macro_f1: number
    readonly test_macro_f1: number
    readonly deployed: boolean
  }[]
}
