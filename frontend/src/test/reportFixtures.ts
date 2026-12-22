import { CLASS_NAMES } from '@/lib/classColors'
import type { ReportResponse } from '@/features/report/types'

const DIAGONAL_COUNT = 10

/** Báo cáo rút gọn cùng cấu trúc với /api/report; số gần với report.json thật.
 * Cố ý khác thứ tự thường gặp: seed đang chạy không đứng đầu, SHAP không theo hạng, gain xếp khác SHAP. */
export function makeReport(overrides: Partial<ReportResponse> = {}): ReportResponse {
  return {
    meta: {
      model: 'lightgbm-33',
      run: 'runs/lgbm/run-full',
      deployed_seed: 1,
      class_names: [...CLASS_NAMES],
      n_csv_rows: 16940496,
      n_train_rows: 622857,
      n_val_rows: 207619,
      n_test_rows: 207620,
      sources: {
        shap_ranking: 'runs/shap/run-shap/shap_ranking.csv',
        k_curve: 'runs/shap/run-shap/k_curve.csv',
      },
    },
    headline: {
      n_features: 33,
      n_seeds: 5,
      macro_f1: { mean: 0.7682, std: 0.002009 },
      macro_recall: { mean: 0.7619, std: 0.002468 },
      train_seconds: { mean: 86.5, std: 8.7 },
      infer_seconds: { mean: 3.9, std: 0.9 },
      majority_macro_f1: 0.04208,
    },
    seeds: [
      { seed: 0, best_iteration: 139, val_macro_f1: 0.79023, test_macro_f1: 0.770657, deployed: false },
      { seed: 1, best_iteration: 96, val_macro_f1: 0.78953, test_macro_f1: 0.769328, deployed: true },
    ],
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
        { model: 'LightGBM', full: { mean: 0.7682, std: 0.002009 }, top: { mean: 0.74817, std: 0.002628 } },
        { model: 'Logistic regression', full: { mean: 0.50988, std: 0 }, top: { mean: 0.3037, std: 0 } },
      ],
    },
    per_class: CLASS_NAMES.map((name, id) => ({
      class_id: id,
      class_name: name,
      n_rows: name === 'Backdoor' ? 24 : 1000,
      f1_full: { mean: name === 'Backdoor' ? 0.6511 : 0.95, std: 0.02 },
      f1_top: { mean: name === 'Backdoor' ? 0.5491 : 0.94, std: 0.02 },
      recall_full: { mean: name === 'Backdoor' ? 0.575 : 0.93, std: 0.01 },
      recall_top: { mean: name === 'Backdoor' ? 0.4417 : 0.92, std: 0.01 },
    })),
    confusion_matrix: {
      labels: [...CLASS_NAMES],
      counts: CLASS_NAMES.map((_, i) => CLASS_NAMES.map((__, j) => (i === j ? DIAGONAL_COUNT : 0))),
    },
    k_curve: [
      { k: 3, macro_f1: { mean: 0.5288, std: 0.0006 } },
      { k: 8, macro_f1: { mean: 0.7762, std: 0.0042 } },
      { k: 33, macro_f1: { mean: 0.7853, std: 0.0018 } },
    ],
    shap_ranking: [
      { rank: 2, feature: 'IN_BYTES', mean_abs_shap: 0.2 },
      { rank: 1, feature: 'L7_PROTO', mean_abs_shap: 0.50288 },
    ],
    gain_importance: [
      { feature: 'IN_BYTES', gain_pct: 12.5 },
      { feature: 'L7_PROTO', gain_pct: 4.1 },
    ],
    ...overrides,
  }
}
