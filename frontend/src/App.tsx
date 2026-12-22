import { Navigate, Route, Routes } from 'react-router-dom'
import { AppShell } from '@/components/layout/AppShell'
import { BatchPage } from '@/pages/BatchPage'
import { LivePage } from '@/pages/LivePage'
import { PredictPage } from '@/pages/PredictPage'
import { ReportPage } from '@/pages/ReportPage'

export default function App() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route index element={<Navigate to="/predict" replace />} />
        <Route path="predict" element={<PredictPage />} />
        <Route path="batch" element={<BatchPage />} />
        <Route path="live" element={<LivePage />} />
        <Route path="report" element={<ReportPage />} />
      </Route>
    </Routes>
  )
}
