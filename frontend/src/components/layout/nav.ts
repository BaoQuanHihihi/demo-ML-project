export interface NavItem {
  to: string
  label: string
}

export const NAV_ITEMS: readonly NavItem[] = [
  { to: '/predict', label: 'Mẫu đơn lẻ' },
  { to: '/batch', label: 'Phân tích hàng loạt' },
  { to: '/live', label: 'Giám sát' },
  { to: '/report', label: 'Kết quả' },
]
