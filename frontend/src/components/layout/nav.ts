import { Activity, ChartColumn, FileSpreadsheet, ScanSearch, type LucideIcon } from 'lucide-react'

export interface NavItem {
  to: string
  label: string
  icon: LucideIcon
}

export const NAV_ITEMS: readonly NavItem[] = [
  { to: '/predict', label: 'Mẫu đơn lẻ', icon: ScanSearch },
  { to: '/batch', label: 'Phân tích hàng loạt', icon: FileSpreadsheet },
  { to: '/live', label: 'Giám sát', icon: Activity },
  { to: '/report', label: 'Kết quả', icon: ChartColumn },
]
