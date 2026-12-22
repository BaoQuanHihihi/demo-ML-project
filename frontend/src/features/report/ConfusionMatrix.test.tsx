import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test } from 'vitest'
import { ConfusionMatrix } from './ConfusionMatrix'

const LABELS = ['Benign', 'DDoS']
const COUNTS = [
  [1500, 500],
  [0, 40],
]

test('shows absolute counts first, then row-normalized shares after toggling', async () => {
  const user = userEvent.setup()
  render(<ConfusionMatrix labels={LABELS} counts={COUNTS} unit="dòng" />)

  expect(screen.getByText('1,500')).toBeInTheDocument()

  await user.click(screen.getByRole('tab', { name: 'Chuẩn hóa theo hàng' }))

  expect(screen.getByText('75.0%')).toBeInTheDocument()
  expect(screen.getByText('100.0%')).toBeInTheDocument()
  expect(screen.queryByText('1,500')).not.toBeInTheDocument()
})

test('describes each cell with true class, predicted class and count', () => {
  render(<ConfusionMatrix labels={LABELS} counts={COUNTS} unit="dòng" />)

  expect(screen.getByTitle('Thật: Benign, Dự đoán: DDoS, n = 500 dòng')).toBeInTheDocument()
})
