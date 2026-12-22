import { fireEvent, render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { FileDrop } from './FileDrop'

const csv = new File(['L7_PROTO\n1\n'], 'flows.csv', { type: 'text/csv' })
const dropData = { dataTransfer: { files: { item: () => csv } } }

function renderDrop(disabled = false) {
  const onFileChange = vi.fn()
  render(<FileDrop file={null} disabled={disabled} onFileChange={onFileChange} />)
  const zone = screen.getByText(/Kéo-thả file CSV vào đây/).closest('label')!
  return { zone, onFileChange }
}

test('dropping a file hands it over, highlighting the zone while dragging', () => {
  const { zone, onFileChange } = renderDrop()

  fireEvent.dragOver(zone)
  expect(zone).toHaveClass('border-primary', 'bg-accent')
  fireEvent.dragLeave(zone)
  expect(zone).not.toHaveClass('bg-accent')
  fireEvent.drop(zone, dropData)

  expect(onFileChange).toHaveBeenCalledWith(csv)
})

test('ignores a drop while a run is in progress', () => {
  const { zone, onFileChange } = renderDrop(true)

  fireEvent.drop(zone, dropData)

  expect(onFileChange).not.toHaveBeenCalled()
})
