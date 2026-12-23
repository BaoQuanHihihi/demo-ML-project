import { CLASS_NAMES } from '@/lib/classColors'
import type { ReportResponse } from '@/features/report/types'

const DIAGONAL_COUNT = 10

/** Báo cáo rút gọn cùng cấu trúc với /api/report; số gần với report.json thật.
 * Cố ý khác thứ tự thường gặp: SHAP không theo hạng. */
export function makeReport(overrides: Partial<ReportResponse> = {}): ReportResponse {
  return {
    meta: {
      model: 'logreg-33',
      run: 'runs/logreg/run-full',
      deployed_seed: 0,
      class_names: [...CLASS_NAMES],
      n_csv_rows: 16940496,
      n_train_rows: 622857,
      n_val_rows: 207619,
      n_test_rows: 207620,
      sources: { logreg_full: 'runs/logreg/run-full' },
    },
    headline: {
      n_features: 33,
      n_seeds: 5,
      macro_f1: { mean: 0.50988, std: 0 },
      macro_recall: { mean: 0.46539, std: 0 },
      train_seconds: { mean: 16.4, std: 0.2 },
      infer_seconds: { mean: 0.04, std: 0.01 },
      majority_macro_f1: 0.04208,
    },
    training: {
      input_transform: 'log1p',
      solver: 'lbfgs',
      C: 10,
      max_iter: 1000,
      n_iter: 314,
      val_macro_f1: 0.51284,
      test_macro_f1: 0.50988,
      seeds_identical: true,
    },
    comparison: {
      top_features: [
        'L7_PROTO',
        'TCP_WIN_MAX_OUT',
        'TCP_WIN_MAX_IN',
        'LONGEST_FLOW_PKT',
        'IN_BYTES',
        'FLOW_DURATION_MILLISECONDS',
        'RETRANSMITTED_OUT_PKTS',
        'OUT_BYTES',
      ],
      rows: [
        { model: 'Logistic regression', full: { mean: 0.50988, std: 0 }, top: { mean: 0.3037, std: 0 } },
      ],
    },
    per_class: CLASS_NAMES.map((name, id) => ({
      class_id: id,
      class_name: name,
      n_rows: name === 'Backdoor' ? 24 : 1000,
      f1_full: { mean: name === 'Backdoor' ? 0.1429 : 0.95, std: 0 },
      f1_top: { mean: name === 'Backdoor' ? 0 : 0.94, std: 0 },
      recall_full: { mean: name === 'Backdoor' ? 0.0833 : 0.93, std: 0 },
      recall_top: { mean: name === 'Backdoor' ? 0 : 0.92, std: 0 },
    })),
    confusion_matrix: {
      labels: [...CLASS_NAMES],
      counts: CLASS_NAMES.map((_, i) => CLASS_NAMES.map((__, j) => (i === j ? DIAGONAL_COUNT : 0))),
    },
    shap_ranking: [
      { rank: 2, feature: 'IN_BYTES', mean_abs_shap: 1.0933, top_class: 'DDoS', top_coefficient: -1.989 },
      { rank: 1, feature: 'OUT_PKTS', mean_abs_shap: 2.04236, top_class: 'MITM', top_coefficient: 3.875 },
    ],
    ...overrides,
  }
}
