/** 10 lớp của NF-ToN-IoT-v2 và màu cố định dùng thống nhất ở mọi biểu đồ, badge, bảng. */

export const CLASS_NAMES = [
  'Benign',
  'Scanning',
  'XSS',
  'DDoS',
  'Password',
  'DoS',
  'Injection',
  'Backdoor',
  'MITM',
  'Ransomware',
] as const

export type ClassName = (typeof CLASS_NAMES)[number]

/** Benign trung tính (xanh lá dịu); các lớp tấn công dùng màu nổi, khác nhau rõ rệt. */
export const CLASS_COLORS: Readonly<Record<ClassName, string>> = {
  Benign: '#7fb08a',
  Scanning: '#e69f00',
  XSS: '#d55e00',
  DDoS: '#cc2936',
  Password: '#9b5de5',
  DoS: '#0072b2',
  Injection: '#e056a0',
  Backdoor: '#1b1b3a',
  MITM: '#00a6a6',
  Ransomware: '#8c564b',
}

export function classColor(name: ClassName): string {
  return CLASS_COLORS[name]
}
