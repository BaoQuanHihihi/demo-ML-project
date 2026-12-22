import { ChevronsUpDown } from 'lucide-react'
import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Command, CommandEmpty, CommandGroup, CommandInput, CommandItem, CommandList } from '@/components/ui/command'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'
import { cn } from '@/lib/utils'
import { FieldShell } from './FieldShell'
import { errorId, noteId } from './fieldIds'
import { codeText, formatNumber } from './format'
import type { CodeValue, FeatureInfo } from './types'

interface CodeFieldProps {
  readonly info: FeatureInfo
  readonly value: string
  readonly error?: string
  readonly note?: string
  readonly onChange: (value: string) => void
}

/** Số thập phân không âm: `47`, `12.34` (L7_PROTO là số nDPI thập phân). */
const NON_NEGATIVE_NUMBER = /^\d+(\.\d+)?$/

function sameNumber(option: CodeValue, text: string): boolean {
  return text !== '' && Number(text) === option.value
}

/** Danh sách của /api/meta đúng bằng các giá trị có trong train, nên giá trị ngoài danh sách là chưa thấy. */
const UNSEEN_SUFFIX = ' (chưa thấy ở train)'

/** Ô chọn cho trường dạng mã (giao thức, cờ TCP, loại ICMP…): tìm trong các giá trị của train hoặc gõ giá trị khác. */
export function CodeField({ info, value, error, note, onChange }: CodeFieldProps) {
  const id = `field-${info.name}`
  const [open, setOpen] = useState(false)
  const [search, setSearch] = useState('')

  const options = info.values ?? []
  const text = value.trim()
  const selected = options.find((option) => sameNumber(option, text))
  const customValue = NON_NEGATIVE_NUMBER.test(search.trim()) ? search.trim() : null
  const customIsNew = customValue !== null && !options.some((option) => sameNumber(option, customValue))

  function choose(next: string) {
    onChange(next)
    setOpen(false)
    setSearch('')
  }

  const display = selected
    ? codeText(selected.value, selected.label)
    : text !== ''
      ? `${text}${note ? '' : UNSEEN_SUFFIX}`
      : 'Chọn giá trị…'

  return (
    <FieldShell id={id} name={info.name} description={info.description} error={error} note={note}>
      <Popover open={open} onOpenChange={setOpen}>
        <PopoverTrigger asChild>
          <Button
            id={id}
            type="button"
            variant="outline"
            role="combobox"
            aria-expanded={open}
            aria-labelledby={`${id}-label`}
            aria-invalid={error ? true : undefined}
            aria-describedby={error ? errorId(id) : note ? noteId(id) : undefined}
            className={cn(
              'h-8 w-full justify-between border-input text-base font-normal',
              text === '' ? 'text-muted-foreground' : 'text-foreground',
              error && 'border-danger ring-3 ring-danger/20',
            )}
          >
            <span className="truncate" title={display}>{display}</span>
            <ChevronsUpDown className="size-4 shrink-0 opacity-50" />
          </Button>
        </PopoverTrigger>
        <PopoverContent align="start" className="w-(--radix-popover-trigger-width) min-w-56 p-0">
          <Command label={`Tìm ${info.name}`}>
            <CommandInput
              value={search}
              onValueChange={setSearch}
              placeholder="Tìm giá trị hoặc nhãn…"
            />
            <CommandList>
              <CommandEmpty>Không có giá trị phù hợp.</CommandEmpty>
              <CommandGroup>
                {options.map((option) => (
                  <CommandItem
                    key={option.value}
                    value={`${option.value} ${option.label ?? ''}`}
                    data-checked={sameNumber(option, text)}
                    onSelect={() => choose(String(option.value))}
                  >
                    <span>{codeText(option.value, option.label)}</span>
                    <span className="ml-auto text-xs text-muted-foreground">{formatNumber(option.count)}</span>
                  </CommandItem>
                ))}
                {customIsNew && customValue !== null && (
                  <CommandItem value={customValue} onSelect={() => choose(customValue)}>
                    Dùng giá trị {customValue}{UNSEEN_SUFFIX}
                  </CommandItem>
                )}
              </CommandGroup>
            </CommandList>
            <p className="border-t px-2 py-1.5 text-xs text-muted-foreground">
              Số bên phải = số dòng train có giá trị này.
            </p>
          </Command>
        </PopoverContent>
      </Popover>
    </FieldShell>
  )
}
