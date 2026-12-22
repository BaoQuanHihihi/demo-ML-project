import { screen, waitFor, within } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { describe, expect, test } from 'vitest'
import type { PredictRequest } from '@/features/predict/types'
import { server } from '@/test/server'
import { errorBody, FEATURE_NAMES, ICMP_TRANSFORM, makePrediction, makeSample, metaHandler } from '@/test/predictFixtures'
import { renderPredictPage } from '@/test/renderPredictPage'

type Rendered = ReturnType<typeof renderPredictPage>

/** Nạp một mẫu DDoS vào form rồi bấm Phân loại; trả về các body POST /api/predict đã nhận. */
async function loadSampleAndClassify(
  { user }: Rendered,
  respond: (body: PredictRequest) => Response | Promise<Response>,
  sample = makeSample(),
) {
  const bodies: PredictRequest[] = []
  server.use(
    http.get('*/api/samples', () => HttpResponse.json(sample)),
    http.post('*/api/predict', async ({ request }) => {
      const body = (await request.json()) as PredictRequest
      bodies.push(body)
      return respond(body)
    }),
  )
  await user.click(await screen.findByRole('button', { name: 'Mẫu ngẫu nhiên' }))
  await screen.findByText(`Mẫu test #${sample.row_id}`)
  await user.click(screen.getByRole('button', { name: 'Phân loại' }))
  return bodies
}

describe('PredictPage — classification result', () => {
  test('sends numeric features with explain on and top_k 8, then shows the verdict for a test sample', async () => {
    server.use(metaHandler)
    const page = renderPredictPage()

    const bodies = await loadSampleAndClassify(page, () => HttpResponse.json(makePrediction('DDoS')))

    expect(await screen.findByRole('heading', { name: /DDoS/ })).toBeInTheDocument()
    expect(bodies).toHaveLength(1)
    expect(bodies[0]).toMatchObject({ explain: true, explain_class: null, top_k: 8 })
    expect(bodies[0].features).toMatchObject({ PROTOCOL: 6, L7_PROTO: 7.178, IN_BYTES: 10, CLIENT_TCP_FLAGS: 22 })
    expect(Object.keys(bodies[0].features)).toHaveLength(33)
    expect(screen.getAllByText('90.0%').length).toBeGreaterThan(0)
    expect(screen.getByText('Tấn công')).toBeInTheDocument()
    expect(screen.getByText(/✓ Đúng/)).toBeInTheDocument()
    expect(screen.getByText(/nhãn thật: DDoS/)).toBeInTheDocument()
    expect(screen.getByText(/mẫu test #10423 · đại diện cho 12 luồng trong CSV gốc/)).toBeInTheDocument()
  })

  test('lists the repairs applied: raw → processed value with the reason', async () => {
    server.use(metaHandler)
    const page = renderPredictPage()
    const transforms = [
      ICMP_TRANSFORM,
      {
        feature: 'FLOW_DURATION_MILLISECONDS',
        raw_value: 4294952,
        processed_value: 15,
        rule: 'flow_duration_wraparound' as const,
        reason: 'thời lượng tràn uint32: 4,294,967 − x',
      },
    ]

    await loadSampleAndClassify(page, () => HttpResponse.json(makePrediction('DDoS', { transforms })))

    const list = await screen.findByRole('list', { name: 'Sửa lỗi nProbe đã áp dụng' })
    const items = within(list).getAllByRole('listitem')
    expect(screen.getByText(/Model nhận đủ 33 đặc trưng/)).toBeInTheDocument()
    expect(items.map((item) => item.textContent)).toEqual([
      'ICMP_TYPE2048 → 0PROTOCOL=6, không phải ICMP / ICMPv6',
      'FLOW_DURATION_MILLISECONDS4294952 → 15thời lượng tràn uint32: 4,294,967 − x',
    ])
  })

  test('says so when no value needed repair', async () => {
    server.use(metaHandler)
    const page = renderPredictPage()

    await loadSampleAndClassify(page, () => HttpResponse.json(makePrediction('DDoS', { transforms: [] })))

    expect(await screen.findByText('Không có trường nào bị đổi giá trị.')).toBeInTheDocument()
    expect(screen.queryByRole('list', { name: 'Sửa lỗi nProbe đã áp dụng' })).not.toBeInTheDocument()
  })

  test('shows ✗ Sai with the true class when the prediction differs', async () => {
    server.use(metaHandler)
    const page = renderPredictPage()

    await loadSampleAndClassify(page, () => HttpResponse.json(makePrediction('Scanning')))

    expect(await screen.findByText(/✗ Sai/)).toBeInTheDocument()
    expect(screen.getByText(/nhãn thật: DDoS/)).toBeInTheDocument()
  })

  test('labels Benign predictions as "Bình thường"', async () => {
    server.use(metaHandler)
    const page = renderPredictPage()

    await loadSampleAndClassify(page, () => HttpResponse.json(makePrediction('Benign')), makeSample({ true_class: 'Benign' }))

    expect(await screen.findByText('Bình thường')).toBeInTheDocument()
    expect(screen.queryByText('Tấn công')).not.toBeInTheDocument()
  })

  test('drops the true label once a field was edited by hand', async () => {
    server.use(metaHandler)
    const page = renderPredictPage()
    server.use(
      http.get('*/api/samples', () => HttpResponse.json(makeSample())),
      http.post('*/api/predict', () => HttpResponse.json(makePrediction('DDoS'))),
    )
    await page.user.click(await screen.findByRole('button', { name: 'Mẫu ngẫu nhiên' }))
    await screen.findByText('Mẫu test #10423')

    await page.user.type(screen.getByRole('textbox', { name: 'OUT_BYTES' }), '7')
    await page.user.click(screen.getByRole('button', { name: 'Phân loại' }))

    expect(await screen.findByText('Đã chỉnh sửa — không còn nhãn thật để đối chiếu')).toBeInTheDocument()
    expect(screen.queryByText(/✓ Đúng/)).not.toBeInTheDocument()
    expect(screen.queryByText(/nhãn thật: DDoS/)).not.toBeInTheDocument()
  })

  test('manual input has no true label either', async () => {
    server.use(metaHandler, http.post('*/api/predict', () => HttpResponse.json(makePrediction('XSS'))))
    const { user } = renderPredictPage()
    for (const textbox of await screen.findAllByRole('textbox')) await user.type(textbox, '1')

    await user.click(screen.getByRole('button', { name: 'Phân loại' }))

    expect(await screen.findByText('Nhập tay — không có nhãn thật để đối chiếu')).toBeInTheDocument()
  })

  test('lists all 10 class probabilities, tiny ones as <0.1%', async () => {
    server.use(metaHandler)
    const page = renderPredictPage()
    const response = makePrediction('DDoS')
    response.probabilities[1] = { ...response.probabilities[1], probability: 0.00001 }

    await loadSampleAndClassify(page, () => HttpResponse.json(response))

    const list = await screen.findByRole('list', { name: 'Xác suất từng lớp' })
    expect(within(list).getAllByRole('listitem')).toHaveLength(10)
    expect(within(list).getByText('<0.1%')).toBeInTheDocument()
  })

  test('shows server warnings (e.g. a code never seen in train)', async () => {
    server.use(metaHandler)
    const page = renderPredictPage()

    await loadSampleAndClassify(page, () =>
      HttpResponse.json(makePrediction('DDoS', { warnings: ['CLIENT_TCP_FLAGS=99 chưa thấy ở train'] })),
    )

    expect(await screen.findByText('CLIENT_TCP_FLAGS=99 chưa thấy ở train')).toBeInTheDocument()
  })

  test('shows a skeleton before the first result', async () => {
    server.use(metaHandler)
    const page = renderPredictPage()

    await loadSampleAndClassify(page, async () => {
      await new Promise((resolve) => setTimeout(resolve, 50))
      return HttpResponse.json(makePrediction('DDoS'))
    })

    expect(screen.getByLabelText('Đang phân loại')).toBeInTheDocument()
    expect(await screen.findByRole('heading', { name: /DDoS/ })).toBeInTheDocument()
  })

  test('network failure while classifying shows the backend alert and retry works', async () => {
    server.use(metaHandler)
    const page = renderPredictPage()
    let fail = true

    await loadSampleAndClassify(page, () => (fail ? HttpResponse.error() : HttpResponse.json(makePrediction('DDoS'))))
    expect(await screen.findByText('Không kết nối được backend (:8000)')).toBeInTheDocument()

    fail = false
    await page.user.click(screen.getByRole('button', { name: 'Thử lại' }))

    expect(await screen.findByRole('heading', { name: /DDoS/ })).toBeInTheDocument()
  })
})

describe('PredictPage — result of an earlier input', () => {
  const STALE = /Kết quả của mẫu trước \(#10423\), chưa phải mẫu #777/

  async function classifyThenLoadAnother() {
    server.use(metaHandler)
    const page = renderPredictPage()
    await loadSampleAndClassify(page, () => HttpResponse.json(makePrediction('DDoS')))
    await screen.findByRole('heading', { name: /DDoS/ })
    expect(screen.queryByText(/Kết quả của mẫu trước/)).not.toBeInTheDocument()

    server.use(http.get('*/api/samples', () => HttpResponse.json(makeSample({ row_id: 777 }))))
    await page.user.click(screen.getByRole('button', { name: 'Mẫu ngẫu nhiên' }))
    await screen.findByText('Mẫu test #777')
    return page
  }

  test('loading a new sample keeps the old result but says whose it is', async () => {
    await classifyThenLoadAnother()

    expect(screen.getByText(STALE)).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: /DDoS/ })).toBeInTheDocument()
  })

  test('the notice goes away once the new sample is classified', async () => {
    const { user } = await classifyThenLoadAnother()

    await user.click(screen.getByRole('button', { name: 'Phân loại' }))

    await screen.findByText(/mẫu test #777/)
    expect(screen.queryByText(STALE)).not.toBeInTheDocument()
  })

  test('editing a field after classifying says the form changed', async () => {
    server.use(metaHandler)
    const page = renderPredictPage()
    await loadSampleAndClassify(page, () => HttpResponse.json(makePrediction('DDoS')))
    await screen.findByRole('heading', { name: /DDoS/ })

    await page.user.type(screen.getByRole('textbox', { name: 'IN_BYTES' }), '5')

    expect(screen.getByText(/Form đã thay đổi sau lần phân loại này/)).toBeInTheDocument()
  })
})

describe('PredictPage — 422 validation', () => {
  const details = [
    { field: 'features.IN_BYTES', issue: 'phải ≥ 0', value: -5 },
    { field: 'features.OUT_BYTES', issue: 'thiếu trường bắt buộc', value: null },
  ]
  const validation = () =>
    HttpResponse.json(errorBody('VALIDATION_ERROR', 'Dữ liệu đầu vào không hợp lệ', details), { status: 422 })

  test('marks exactly the offending fields and summarises them above the form', async () => {
    server.use(metaHandler)
    const page = renderPredictPage()

    await loadSampleAndClassify(page, validation)

    const inBytes = await screen.findByRole('textbox', { name: 'IN_BYTES' })
    expect(inBytes).toHaveAttribute('aria-invalid', 'true')
    expect(inBytes).toHaveAccessibleDescription('phải ≥ 0')
    expect(screen.getByRole('textbox', { name: 'OUT_BYTES' })).toHaveAccessibleDescription('thiếu trường bắt buộc')
    expect(screen.getByRole('textbox', { name: 'LONGEST_FLOW_PKT' })).not.toHaveAttribute('aria-invalid')
    expect(screen.getByText(/2 trường cần sửa: IN_BYTES, OUT_BYTES/)).toBeInTheDocument()
    expect(screen.queryByText('Yêu cầu thất bại')).not.toBeInTheDocument()
  })

  test('shortens the summary when many fields are wrong', async () => {
    server.use(metaHandler)
    const page = renderPredictPage()
    const many = FEATURE_NAMES.map((name) => ({ field: `features.${name}`, issue: 'thiếu trường bắt buộc', value: null }))

    await loadSampleAndClassify(page, () =>
      HttpResponse.json(errorBody('VALIDATION_ERROR', 'x', many), { status: 422 }),
    )

    expect(await screen.findByText(/33 trường cần sửa: .* và 30 trường khác\./)).toBeInTheDocument()
  })

  test('marks the L7_PROTO combobox when the nDPI value is rejected', async () => {
    server.use(metaHandler)
    const page = renderPredictPage()

    await loadSampleAndClassify(page, () =>
      HttpResponse.json(
        errorBody('VALIDATION_ERROR', 'x', [{ field: 'features.L7_PROTO', issue: 'phải ≤ 65535', value: 70000 }]),
        { status: 422 },
      ),
    )

    const combobox = await screen.findByRole('combobox', { name: 'L7_PROTO' })
    expect(combobox).toHaveAttribute('aria-invalid', 'true')
    expect(combobox).toHaveAccessibleDescription('phải ≤ 65535')
  })

  test('editing a flagged field clears only its error', async () => {
    server.use(metaHandler)
    const page = renderPredictPage()
    await loadSampleAndClassify(page, validation)
    const inBytes = await screen.findByRole('textbox', { name: 'IN_BYTES' })

    await page.user.type(inBytes, '1')

    expect(inBytes).not.toHaveAttribute('aria-invalid')
    expect(screen.getByRole('textbox', { name: 'OUT_BYTES' })).toHaveAttribute('aria-invalid', 'true')
  })

  test('fixing every flagged field does not turn the old 422 into a request error', async () => {
    server.use(metaHandler)
    const page = renderPredictPage()
    await loadSampleAndClassify(page, validation)

    await page.user.type(await screen.findByRole('textbox', { name: 'IN_BYTES' }), '1')
    await page.user.type(screen.getByRole('textbox', { name: 'OUT_BYTES' }), '1')

    expect(screen.queryByText('Dữ liệu chưa hợp lệ')).not.toBeInTheDocument()
    expect(screen.queryByText('Yêu cầu thất bại')).not.toBeInTheDocument()
  })

  test('a retry that ends in 422 marks the fields', async () => {
    server.use(metaHandler)
    const page = renderPredictPage()
    let down = true
    await loadSampleAndClassify(page, () => (down ? HttpResponse.error() : validation()))
    await screen.findByText('Không kết nối được backend (:8000)')

    down = false
    await page.user.click(screen.getByRole('button', { name: 'Thử lại' }))

    expect(await screen.findByText(/2 trường cần sửa: IN_BYTES, OUT_BYTES/)).toBeInTheDocument()
    expect(screen.queryByText('Yêu cầu thất bại')).not.toBeInTheDocument()
  })

  test('non-numeric text is flagged locally without calling the API', async () => {
    server.use(metaHandler)
    let calls = 0
    server.use(
      http.post('*/api/predict', () => {
        calls += 1
        return HttpResponse.json(makePrediction('DDoS'))
      }),
    )
    const { user } = renderPredictPage()
    await user.type(await screen.findByRole('textbox', { name: 'IN_BYTES' }), 'abc')

    await user.click(screen.getByRole('button', { name: 'Phân loại' }))

    expect(screen.getByRole('textbox', { name: 'IN_BYTES' })).toHaveAccessibleDescription('phải là số')
    expect(calls).toBe(0)
  })

  test('an empty form is sent as-is so the server names every missing field', async () => {
    server.use(metaHandler)
    const bodies: PredictRequest[] = []
    server.use(
      http.post('*/api/predict', async ({ request }) => {
        bodies.push((await request.json()) as PredictRequest)
        return HttpResponse.json(
          errorBody('VALIDATION_ERROR', 'x', [{ field: 'features.IN_BYTES', issue: 'thiếu trường bắt buộc', value: null }]),
          { status: 422 },
        )
      }),
    )
    const { user } = renderPredictPage()

    await user.click(await screen.findByRole('button', { name: 'Phân loại' }))

    expect(await screen.findByRole('textbox', { name: 'IN_BYTES' })).toHaveAccessibleDescription('thiếu trường bắt buộc')
    expect(bodies[0].features).toEqual({})
  })
})

describe('PredictPage — SHAP waterfall', () => {
  test('states the logit unit and lays out bias → top features → others → raw score', async () => {
    server.use(metaHandler)
    const page = renderPredictPage()

    await loadSampleAndClassify(page, () => HttpResponse.json(makePrediction('DDoS')))

    const list = await screen.findByRole('list', { name: 'Đóng góp SHAP cho lớp DDoS' })
    const rows = within(list).getAllByRole('listitem')
    expect(rows.map((row) => row.textContent)).toEqual([
      'Giá trị nền (bias)-2.00',
      'TCP_WIN_MAX_IN = 10+2.00',
      'L7_PROTO = 7.178+0.50',
      'IN_BYTES = 10\u22120.25',
      '30 đặc trưng khác+0.75',
      'Raw score1.00',
    ])
    expect(screen.getByText(/Vì sao\? \(SHAP, đơn vị logit\)/)).toBeInTheDocument()
    expect(screen.getByText(/chưa qua softmax/)).toBeInTheDocument()
  })

  test('choosing another class re-requests the explanation for that class and keeps the same input', async () => {
    server.use(metaHandler)
    const page = renderPredictPage()
    const bodies = await loadSampleAndClassify(page, (body) =>
      HttpResponse.json(
        body.explain_class === 'XSS'
          ? makePrediction('DDoS', { explanation: { ...makePrediction('XSS').explanation!, class_name: 'XSS' } })
          : makePrediction('DDoS'),
      ),
    )
    await screen.findByRole('list', { name: 'Đóng góp SHAP cho lớp DDoS' })

    await page.user.click(screen.getByRole('combobox', { name: 'Giải thích cho lớp' }))
    await page.user.click(await screen.findByRole('option', { name: /^XSS/ }))

    expect(await screen.findByRole('list', { name: 'Đóng góp SHAP cho lớp XSS' })).toBeInTheDocument()
    expect(bodies).toHaveLength(2)
    expect(bodies[1].explain_class).toBe('XSS')
    expect(bodies[1].features).toEqual(bodies[0].features)
    expect(screen.getByRole('heading', { name: /DDoS/ })).toBeInTheDocument()
  })

  test('when the sample was misclassified it suggests explaining the true class', async () => {
    server.use(metaHandler)
    const page = renderPredictPage()
    const bodies = await loadSampleAndClassify(page, (body) =>
      HttpResponse.json(
        body.explain_class === 'DDoS'
          ? makePrediction('Scanning', { explanation: { ...makePrediction('DDoS').explanation! } })
          : makePrediction('Scanning'),
      ),
    )

    await page.user.click(await screen.findByRole('button', { name: 'Xem lớp thật (DDoS)' }))

    await waitFor(() => expect(bodies).toHaveLength(2))
    expect(bodies[1].explain_class).toBe('DDoS')
    expect(await screen.findByRole('list', { name: 'Đóng góp SHAP cho lớp DDoS' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Xem lớp thật (DDoS)' })).not.toBeInTheDocument()
  })

  test('does not suggest the true class when the prediction is correct', async () => {
    server.use(metaHandler)
    const page = renderPredictPage()

    await loadSampleAndClassify(page, () => HttpResponse.json(makePrediction('DDoS')))

    await screen.findByRole('list', { name: 'Đóng góp SHAP cho lớp DDoS' })
    expect(screen.queryByRole('button', { name: /Xem lớp thật/ })).not.toBeInTheDocument()
  })

  test('keeps the previous result and shows an error when switching class fails', async () => {
    server.use(metaHandler)
    const page = renderPredictPage()
    await loadSampleAndClassify(page, (body) =>
      body.explain_class === 'XSS'
        ? HttpResponse.json(errorBody('INTERNAL_ERROR', 'Lỗi máy chủ'), { status: 500 })
        : HttpResponse.json(makePrediction('DDoS')),
    )
    await screen.findByRole('list', { name: 'Đóng góp SHAP cho lớp DDoS' })

    await page.user.click(screen.getByRole('combobox', { name: 'Giải thích cho lớp' }))
    await page.user.click(await screen.findByRole('option', { name: /^XSS/ }))

    expect(await screen.findByText('Lỗi máy chủ')).toBeInTheDocument()
    expect(screen.getByRole('list', { name: 'Đóng góp SHAP cho lớp DDoS' })).toBeInTheDocument()
  })
})
