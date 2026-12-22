import { http, HttpResponse } from 'msw'
import { CLASS_NAMES, type ClassName } from '@/lib/classColors'
import type {
  ClassProbability,
  MetaResponse,
  PredictResponse,
  RawFlowFeatures,
  SampleResponse,
  ShapExplanation,
  TransformInfo,
} from '@/features/predict/types'

type CodeValues = NonNullable<MetaResponse['features'][number]['values']>

/** Các trường dạng mã cùng vài giá trị đã thấy ở train (rút gọn từ /api/meta thật). */
const CODE_VALUES: Readonly<Record<string, CodeValues>> = {
  PROTOCOL: [
    { value: 1, label: 'ICMP', count: 8453 },
    { value: 6, label: 'TCP', count: 542703 },
    { value: 17, label: 'UDP', count: 71552 },
  ],
  L7_PROTO: [
    { value: 0, label: null, count: 1000 },
    { value: 7, label: null, count: 500 },
    { value: 7.178, label: null, count: 20 },
  ],
  TCP_FLAGS: [
    { value: 0, label: 'Không có cờ', count: 900 },
    { value: 27, label: 'FIN|SYN|PSH|ACK', count: 100 },
  ],
  CLIENT_TCP_FLAGS: [
    { value: 0, label: 'Không có cờ', count: 900 },
    { value: 22, label: 'SYN|RST|ACK', count: 100 },
  ],
  SERVER_TCP_FLAGS: [
    { value: 0, label: 'Không có cờ', count: 900 },
    { value: 18, label: 'SYN|ACK', count: 100 },
  ],
  ICMP_TYPE: [
    { value: 0, label: 'Không có / echo reply', count: 990 },
    { value: 2048, label: 'loại 8, mã 0', count: 10 },
  ],
  DNS_QUERY_TYPE: [
    { value: 0, label: 'Không phải DNS', count: 1000 },
    { value: 1, label: 'A', count: 10 },
  ],
  FTP_COMMAND_RET_CODE: [
    { value: 0, label: 'Không phải FTP', count: 1000 },
    { value: 230, label: null, count: 3 },
  ],
}

const NUMERICAL = [
  'IN_BYTES',
  'IN_PKTS',
  'OUT_BYTES',
  'OUT_PKTS',
  'FLOW_DURATION_MILLISECONDS',
  'DURATION_IN',
  'DURATION_OUT',
  'MIN_TTL',
  'MAX_TTL',
  'LONGEST_FLOW_PKT',
  'SHORTEST_FLOW_PKT',
  'RETRANSMITTED_IN_BYTES',
  'RETRANSMITTED_IN_PKTS',
  'RETRANSMITTED_OUT_BYTES',
  'RETRANSMITTED_OUT_PKTS',
  'SRC_TO_DST_AVG_THROUGHPUT',
  'DST_TO_SRC_AVG_THROUGHPUT',
  'NUM_PKTS_UP_TO_128_BYTES',
  'NUM_PKTS_128_TO_256_BYTES',
  'NUM_PKTS_256_TO_512_BYTES',
  'NUM_PKTS_512_TO_1024_BYTES',
  'NUM_PKTS_1024_TO_1514_BYTES',
  'TCP_WIN_MAX_IN',
  'TCP_WIN_MAX_OUT',
  'DNS_TTL_ANSWER',
] as const

export const CODE_NAMES: readonly string[] = Object.keys(CODE_VALUES)

export const META: MetaResponse = {
  model: 'lightgbm-33',
  best_iteration: 139,
  domain_source: 'data/processed/dataset.parquet (train)',
  n_train_rows: 622857,
  features: [
    ...CODE_NAMES.map((name) => ({
      name,
      kind: 'code' as const,
      description: `Mô tả ${name}`,
      max_value: 65535,
      values: CODE_VALUES[name],
      range: null,
    })),
    ...NUMERICAL.map((name) => ({
      name,
      kind: 'numerical' as const,
      description: `Mô tả ${name}`,
      max_value: 4294967295,
      values: null,
      range: { min: 0, p1: 0, p50: 100, p99: 1000, max: 5000 },
    })),
  ],
  classes: CLASS_NAMES.map((name, id) => ({ id, name, color: '#000000', is_attack: id !== 0 })),
}

export const FEATURE_NAMES: readonly string[] = META.features.map((feature) => feature.name)

export function makeFeatures(overrides: Partial<RawFlowFeatures> = {}): RawFlowFeatures {
  const base = Object.fromEntries(FEATURE_NAMES.map((name) => [name, 10])) as unknown as RawFlowFeatures
  return {
    ...base,
    PROTOCOL: 6,
    L7_PROTO: 7.178,
    TCP_FLAGS: 27,
    CLIENT_TCP_FLAGS: 22,
    SERVER_TCP_FLAGS: 18,
    ICMP_TYPE: 0,
    DNS_QUERY_TYPE: 0,
    FTP_COMMAND_RET_CODE: 0,
    ...overrides,
  }
}

export function makeSample(overrides: Partial<SampleResponse> = {}): SampleResponse {
  return { row_id: 10423, features: makeFeatures(), true_class: 'DDoS', flow_count: 12, ...overrides }
}

export function makeProbabilities(top: ClassName, topProbability = 0.9): ClassProbability[] {
  const rest = CLASS_NAMES.filter((name) => name !== top)
  const each = (1 - topProbability) / rest.length
  return [top, ...rest].map((name) => ({
    class_id: CLASS_NAMES.indexOf(name),
    class_name: name,
    probability: name === top ? topProbability : each,
  }))
}

export function makeExplanation(className: ClassName): ShapExplanation {
  return {
    class_name: className,
    unit: 'logit',
    bias: -2,
    raw_score: 1,
    top: [
      { feature: 'TCP_WIN_MAX_IN', value: 10, processed_value: 10, contribution: 2 },
      { feature: 'L7_PROTO', value: 7.178, processed_value: 7.178, contribution: 0.5 },
      { feature: 'IN_BYTES', value: 10, processed_value: 10, contribution: -0.25 },
    ],
    others_contribution: 0.75,
  }
}

/** 33 giá trị model nhận: giống đầu vào, trừ trường đã được sửa lỗi nProbe. */
export function makeProcessedFeatures(): PredictResponse['processed_features'] {
  return makeFeatures({ ICMP_TYPE: 0 })
}

export const ICMP_TRANSFORM: TransformInfo = {
  feature: 'ICMP_TYPE',
  raw_value: 2048,
  processed_value: 0,
  rule: 'icmp_type_non_icmp',
  reason: 'PROTOCOL=6, không phải ICMP / ICMPv6',
}

export function makePrediction(predicted: ClassName, overrides: Partial<PredictResponse> = {}): PredictResponse {
  const probabilities = makeProbabilities(predicted)
  return {
    predicted: probabilities[0],
    is_attack: predicted !== 'Benign',
    probabilities,
    warnings: [],
    processed_features: makeProcessedFeatures(),
    transforms: [ICMP_TRANSFORM],
    explanation: makeExplanation(predicted),
    ...overrides,
  }
}

export function errorBody(code: string, message: string, details: unknown = null) {
  return { error: { code, message, details } }
}

export const metaHandler = http.get('*/api/meta', () => HttpResponse.json(META))
