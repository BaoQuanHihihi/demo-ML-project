import { Pause, Play, RotateCcw } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import type { StreamMode } from './types'
import type { FlowStream } from './useFlowStream'

const MODE_LABELS: Readonly<Record<StreamMode, string>> = {
  balanced: 'Cân bằng lớp',
  traffic: 'Lưu lượng thực',
}
const RATES = [1, 5, 20, 50] as const
const SEED_DIGITS = 9 // luôn nằm trong khoảng backend nhận

const STATUS_TEXT: Partial<Record<FlowStream['status'], string>> = {
  connecting: 'Đang kết nối…',
  reconnecting: 'Mất kết nối, đang thử lại…',
}

/** Nhãn mô phỏng (luôn hiện) cùng chế độ, tốc độ, seed, bắt đầu / tạm dừng / đặt lại. */
export function LiveControls({ stream }: { readonly stream: FlowStream }) {
  return (
    <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
      <p className="flex items-center gap-2 rounded-md border border-amber-500 bg-amber-50 px-3 py-1.5 text-base font-semibold text-amber-900">
        <span aria-hidden>●</span>
        <span>Phát lại mô phỏng từ tập test</span>
      </p>
      <div className="flex items-center gap-2">
        <Label htmlFor="stream-mode" className="text-base">
          Chế độ
        </Label>
        <Select value={stream.mode} onValueChange={(value) => stream.setMode(value as StreamMode)}>
          <SelectTrigger id="stream-mode" className="w-40 text-base">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {Object.entries(MODE_LABELS).map(([value, label]) => (
              <SelectItem key={value} value={value}>
                {label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>
      <div className="flex items-center gap-2">
        <Label htmlFor="stream-rate" className="sr-only">
          Tốc độ
        </Label>
        <Select value={String(stream.rate)} onValueChange={(value) => stream.setRate(Number(value))}>
          <SelectTrigger id="stream-rate" className="w-32 text-base">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {RATES.map((rate) => (
              <SelectItem key={rate} value={String(rate)}>
                {rate} luồng/s
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>
      <div className="flex items-center gap-2">
        <Label htmlFor="stream-seed" className="text-base">
          Seed
        </Label>
        <Input
          id="stream-seed"
          className="w-24 text-base md:text-base"
          inputMode="numeric"
          placeholder="bất kỳ"
          disabled={stream.running}
          value={stream.seed}
          onChange={(event) => stream.setSeed(event.target.value.replace(/\D/g, '').slice(0, SEED_DIGITS))}
        />
      </div>
      <div className="flex gap-2">
        <Button className="w-28 text-base" onClick={stream.running ? stream.pause : stream.start}>
          {stream.running ? <Pause aria-hidden /> : <Play aria-hidden />}
          {stream.running ? 'Tạm dừng' : 'Bắt đầu'}
        </Button>
        <Button variant="outline" size="icon" aria-label="Đặt lại" title="Đặt lại" onClick={stream.reset}>
          <RotateCcw aria-hidden />
        </Button>
      </div>
      <p role="status" className="text-base text-muted-foreground">
        {STATUS_TEXT[stream.status]}
      </p>
    </div>
  )
}
