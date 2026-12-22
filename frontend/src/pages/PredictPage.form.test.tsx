import { screen, within } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { describe, expect, test } from 'vitest'
import { server } from '@/test/server'
import { CODE_NAMES, errorBody, makeFeatures, makeSample, metaHandler } from '@/test/predictFixtures'
import { renderPredictPage } from '@/test/renderPredictPage'

async function pickClass(user: ReturnType<typeof renderPredictPage>['user'], name: string) {
  await user.click(await screen.findByRole('combobox', { name: 'Lớp thật' }))
  await user.click(await screen.findByRole('option', { name }))
}

describe('PredictPage — loading the form', () => {
  test('shows a skeleton while /api/meta loads, then the 33 fields (8 codes + 25 numeric)', async () => {
    server.use(metaHandler)

    renderPredictPage()

    expect(screen.getByLabelText('Đang tải biểu mẫu')).toBeInTheDocument()
    expect(await screen.findByRole('combobox', { name: 'L7_PROTO' })).toBeInTheDocument()
    expect(CODE_NAMES).toHaveLength(8)
    for (const name of CODE_NAMES) {
      expect(screen.getByRole('combobox', { name })).toBeInTheDocument()
    }
    expect(screen.getAllByRole('textbox')).toHaveLength(25)
    expect(screen.getByText('Mã / cờ (8)')).toBeInTheDocument()
    expect(screen.getByText('Số đo (25)')).toBeInTheDocument()
  })

  test('says the form takes the original NetFlow data (NF-ToN-IoT-v2)', async () => {
    server.use(metaHandler)

    renderPredictPage()

    expect(await screen.findByText(/Dữ liệu NetFlow gốc \(NF-ToN-IoT-v2\)/)).toBeInTheDocument()
  })

  test('shows a red alert with retry when the backend is unreachable, and recovers on retry', async () => {
    server.use(http.get('*/api/meta', () => HttpResponse.error()))
    const { user } = renderPredictPage()

    expect(await screen.findByText('Không kết nối được backend (:8000)')).toBeInTheDocument()

    server.use(metaHandler)
    await user.click(screen.getByRole('button', { name: 'Thử lại' }))

    expect(await screen.findByRole('combobox', { name: 'L7_PROTO' })).toBeInTheDocument()
  })

  test('points to the model copy guide when the model is not loaded (503)', async () => {
    server.use(
      http.get('*/api/meta', () =>
        HttpResponse.json(errorBody('MODEL_NOT_READY', 'Model chưa được nạp xong'), { status: 503 }),
      ),
    )

    renderPredictPage()

    expect(await screen.findByText('Model chưa được nạp')).toBeInTheDocument()
    expect(screen.getByText(/backend\/models\/README\.md/)).toBeInTheDocument()
  })

  test('describes each feature in a tooltip', async () => {
    server.use(metaHandler)
    const { user } = renderPredictPage()

    await user.hover(await screen.findByRole('button', { name: 'Mô tả IN_BYTES' }))

    expect((await screen.findAllByText('Mô tả IN_BYTES')).length).toBeGreaterThan(0)
  })
})

describe('PredictPage — before the first result', () => {
  test('guides to loading a sample, then to the classify button', async () => {
    server.use(metaHandler, http.get('*/api/samples', () => HttpResponse.json(makeSample())))
    const { user } = renderPredictPage()

    const steps = within(await screen.findByRole('list', { name: 'Các bước' }))
    expect(steps.getAllByRole('listitem')).toHaveLength(3)
    expect(steps.getByText('Nạp một mẫu').closest('li')).toHaveAttribute('aria-current', 'step')

    await user.click(screen.getByRole('button', { name: 'Mẫu ngẫu nhiên' }))
    await screen.findByText('Mẫu test #10423')

    expect(steps.getByText('Bấm Phân loại').closest('li')).toHaveAttribute('aria-current', 'step')
    expect(steps.getByText('Nạp một mẫu').closest('li')).not.toHaveAttribute('aria-current')
  })
})

describe('PredictPage — SamplePicker', () => {
  test('"Mẫu lớp X" asks for that class and fills the whole form (PROTOCOL as 6 · TCP, L7 as the nDPI value)', async () => {
    const urls: string[] = []
    server.use(
      metaHandler,
      http.get('*/api/samples', ({ request }) => {
        urls.push(new URL(request.url).search)
        return HttpResponse.json(makeSample())
      }),
    )
    const { user } = renderPredictPage()

    await pickClass(user, 'DDoS')
    await user.click(screen.getByRole('button', { name: 'Mẫu lớp DDoS' }))

    expect(await screen.findByText('Mẫu test #10423')).toBeInTheDocument()
    expect(urls).toEqual(['?cls=DDoS'])
    expect(screen.getByRole('combobox', { name: 'PROTOCOL' })).toHaveTextContent('6 · TCP')
    expect(screen.getByRole('combobox', { name: 'L7_PROTO' })).toHaveTextContent('7.178')
    expect(screen.getByRole('combobox', { name: 'CLIENT_TCP_FLAGS' })).toHaveTextContent('22 · SYN|RST|ACK')
    expect(screen.getByRole('textbox', { name: 'IN_BYTES' })).toHaveValue('10')
  })

  test('the by-class button is disabled until a class is chosen', async () => {
    server.use(metaHandler)
    renderPredictPage()

    expect(await screen.findByRole('button', { name: 'Mẫu theo lớp' })).toBeDisabled()
  })

  test('"Mẫu bị phân loại sai" sends misclassified=true plus the class filter if chosen', async () => {
    const urls: string[] = []
    server.use(
      metaHandler,
      http.get('*/api/samples', ({ request }) => {
        urls.push(new URL(request.url).search)
        return HttpResponse.json(makeSample())
      }),
    )
    const { user } = renderPredictPage()

    await user.click(await screen.findByRole('button', { name: 'Mẫu bị phân loại sai' }))
    await screen.findByText('Mẫu test #10423')
    await pickClass(user, 'XSS')
    await user.click(screen.getByRole('button', { name: 'Mẫu bị phân loại sai' }))

    await screen.findByText('Mẫu test #10423')
    expect(urls).toEqual(['?misclassified=true', '?cls=XSS&misclassified=true'])
  })

  test('"Mẫu ngẫu nhiên" ignores the class filter', async () => {
    const urls: string[] = []
    server.use(
      metaHandler,
      http.get('*/api/samples', ({ request }) => {
        urls.push(new URL(request.url).search)
        return HttpResponse.json(makeSample())
      }),
    )
    const { user } = renderPredictPage()

    await pickClass(user, 'XSS')
    await user.click(screen.getByRole('button', { name: 'Mẫu ngẫu nhiên' }))

    await screen.findByText('Mẫu test #10423')
    expect(urls).toEqual([''])
  })

  test('shows a light "no sample" message on 404 instead of an error alert', async () => {
    server.use(
      metaHandler,
      http.get('*/api/samples', () =>
        HttpResponse.json(errorBody('NOT_FOUND', 'Không có mẫu thỏa điều kiện'), { status: 404 }),
      ),
    )
    const { user } = renderPredictPage()

    await user.click(await screen.findByRole('button', { name: 'Mẫu bị phân loại sai' }))

    expect(await screen.findByText('Không có mẫu thỏa điều kiện.')).toBeInTheDocument()
    expect(screen.queryByText('Yêu cầu thất bại')).not.toBeInTheDocument()
  })

  test('shows a retryable error when the backend is down', async () => {
    server.use(metaHandler, http.get('*/api/samples', () => HttpResponse.error()))
    const { user } = renderPredictPage()

    await user.click(await screen.findByRole('button', { name: 'Mẫu ngẫu nhiên' }))

    expect(await screen.findByText('Không kết nối được backend (:8000)')).toBeInTheDocument()
  })
})

describe('PredictPage — editing fields', () => {
  test('editing any field after loading a sample marks the form as edited', async () => {
    server.use(metaHandler, http.get('*/api/samples', () => HttpResponse.json(makeSample())))
    const { user } = renderPredictPage()
    await user.click(await screen.findByRole('button', { name: 'Mẫu ngẫu nhiên' }))
    await screen.findByText('Mẫu test #10423')

    await user.type(screen.getByRole('textbox', { name: 'IN_BYTES' }), '5')

    expect(screen.getByText('Đã chỉnh sửa — không còn nhãn thật')).toBeInTheDocument()
    expect(screen.queryByText('Mẫu test #10423')).not.toBeInTheDocument()
  })

  test('warns with a yellow border outside train p1–p99 but does not block', async () => {
    server.use(metaHandler)
    const { user } = renderPredictPage()
    const input = await screen.findByRole('textbox', { name: 'IN_BYTES' })

    await user.type(input, '5000')

    expect(input).toHaveAttribute('data-warning', 'true')
    expect(input).toHaveAccessibleDescription(/Ngoài khoảng p1–p99 của train \(0 – 1,000\)/)
    expect(input).not.toHaveAttribute('aria-invalid')

    await user.clear(input)
    await user.type(input, '500')

    expect(input).not.toHaveAttribute('data-warning')
  })

  test('a value nProbe got wrong is announced as repaired, not as unusual', async () => {
    const features = makeFeatures({ PROTOCOL: 6, ICMP_TYPE: 25674, FLOW_DURATION_MILLISECONDS: 4294405 })
    server.use(metaHandler, http.get('*/api/samples', () => HttpResponse.json(makeSample({ features }))))
    const { user } = renderPredictPage()

    await user.click(await screen.findByRole('button', { name: 'Mẫu ngẫu nhiên' }))
    await screen.findByText('Mẫu test #10423')

    const icmp = screen.getByRole('combobox', { name: 'ICMP_TYPE' })
    expect(icmp).toHaveTextContent(/^25674$/)
    expect(icmp).toHaveAccessibleDescription('Luồng không phải ICMP; sẽ được đưa về 0.')
    const duration = screen.getByRole('textbox', { name: 'FLOW_DURATION_MILLISECONDS' })
    expect(duration).toHaveAccessibleDescription('nProbe ghi tràn số; sẽ được sửa thành 562.')
    expect(duration).not.toHaveAttribute('data-warning')
  })

  test('code combobox is searchable by value or label', async () => {
    server.use(metaHandler)
    const { user } = renderPredictPage()

    await user.click(await screen.findByRole('combobox', { name: 'L7_PROTO' }))
    await user.type(screen.getByRole('combobox', { name: 'Tìm L7_PROTO' }), '7.178')
    const list = await screen.findByRole('listbox')

    expect(within(list).getByText('7.178')).toBeInTheDocument()
    expect(within(list).queryByText('7')).not.toBeInTheDocument()

    await user.click(within(list).getByText('7.178'))

    expect(screen.getByRole('combobox', { name: 'L7_PROTO' })).toHaveTextContent('7.178')
  })

  test('options read "6 · TCP" with the number of train rows next to each', async () => {
    server.use(metaHandler)
    const { user } = renderPredictPage()

    await user.click(await screen.findByRole('combobox', { name: 'PROTOCOL' }))
    const list = await screen.findByRole('listbox')

    expect(within(list).getAllByRole('option').map((option) => option.textContent)).toEqual([
      '1 · ICMP8,453',
      '6 · TCP542,703',
      '17 · UDP71,552',
    ])
    expect(screen.getByText('Số bên phải = số dòng train có giá trị này.')).toBeInTheDocument()
  })

  test('L7_PROTO accepts a typed decimal value and says train never had it', async () => {
    server.use(metaHandler)
    const { user } = renderPredictPage()

    await user.click(await screen.findByRole('combobox', { name: 'L7_PROTO' }))
    await user.type(screen.getByRole('combobox', { name: 'Tìm L7_PROTO' }), '12.34')
    await user.click(await screen.findByText('Dùng giá trị 12.34 (chưa thấy ở train)'))

    expect(screen.getByRole('combobox', { name: 'L7_PROTO' })).toHaveTextContent('12.34 (chưa thấy ở train)')
  })

  test('a typed value that is already listed is not offered a second time', async () => {
    server.use(metaHandler)
    const { user } = renderPredictPage()

    await user.click(await screen.findByRole('combobox', { name: 'CLIENT_TCP_FLAGS' }))
    await user.type(screen.getByRole('combobox', { name: 'Tìm CLIENT_TCP_FLAGS' }), '22')

    expect(await screen.findByText('22 · SYN|RST|ACK')).toBeInTheDocument()
    expect(screen.queryByText(/Dùng giá trị/)).not.toBeInTheDocument()
  })

  test('"Xóa form" empties every field', async () => {
    server.use(metaHandler, http.get('*/api/samples', () => HttpResponse.json(makeSample())))
    const { user } = renderPredictPage()
    await user.click(await screen.findByRole('button', { name: 'Mẫu ngẫu nhiên' }))
    await screen.findByText('Mẫu test #10423')

    await user.click(screen.getByRole('button', { name: 'Xóa form' }))

    expect(screen.getByRole('textbox', { name: 'IN_BYTES' })).toHaveValue('')
    expect(screen.getByRole('combobox', { name: 'L7_PROTO' })).toHaveTextContent('Chọn giá trị…')
    expect(screen.getByText('Nhập tay')).toBeInTheDocument()
  })
})
