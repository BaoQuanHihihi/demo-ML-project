import { render, screen, within } from '@testing-library/react'
import { expect, test } from 'vitest'
import { KCurve } from './KCurve'
import { SeedTable } from './SeedTable'
import type { LightGbmReport } from './types'

const REPORT: LightGbmReport = {
  meta: { sources: { k_curve: 'runs/shap/run-shap/k_curve.csv' } },
  comparison: { top_features: Array.from({ length: 8 }, (_, i) => `F${i}`) },
  k_curve: [
    { k: 3, macro_f1: { mean: 0.5288, std: 0.0006 } },
    { k: 8, macro_f1: { mean: 0.7762, std: 0.0042 } },
    { k: 33, macro_f1: { mean: 0.7853, std: 0.0018 } },
  ],
  seeds: [
    { seed: 0, best_iteration: 139, val_macro_f1: 0.79023, test_macro_f1: 0.770657, deployed: false },
    { seed: 1, best_iteration: 96, val_macro_f1: 0.78953, test_macro_f1: 0.769328, deployed: true },
  ],
}

function rowTexts(table: HTMLElement): (string | null)[][] {
  return within(table)
    .getAllByRole('row')
    .map((row) => [...row.children].map((cell) => cell.textContent))
}

test('lists each training seed and marks the one the demo runs', () => {
  render(<SeedTable report={REPORT} />)

  const table = screen.getByRole('table', { name: 'Kết quả từng seed' })
  expect(rowTexts(table)).toEqual([
    ['Seed', 'Số vòng boosting', 'Macro-F1 (val)', 'Macro-F1 (test)'],
    ['0', '139', '0.7902', '0.7707'],
    ['1 (đang chạy)', '96', '0.7895', '0.7693'],
  ])
})

test('says the k-curve is validation data from an earlier run, and reads out its points', () => {
  render(<KCurve report={REPORT} />)

  const chart = screen.getByRole('img', { name: /Macro-F1 theo số đặc trưng k/ })
  expect(chart).toHaveAccessibleName(/đánh dấu k = 8.*k = 3: 0\.5288, k = 8: 0\.7762, k = 33: 0\.7853/)
  expect(screen.getByText(/tập validation, không phải tập test/)).toHaveTextContent(/một lần huấn luyện LightGBM trước đó/)
})
