import { DatePicker } from 'antd'
import type { GetProps } from 'antd'
import { useEffect, useRef, useState } from 'react'

type RangePickerProps = GetProps<typeof DatePicker.RangePicker>
type DatePickerProps = GetProps<typeof DatePicker>

/**
 * Open state of a date picker that a stray mousedown cannot close.
 *
 * The stock picker closes on any mousedown outside it, and some browser extensions
 * send synthetic mousedowns right after a click, so the calendar vanished before a
 * date could be picked. Here the picker opens on click or focus and closes only when
 * the choice is complete, on Escape, or on a real (trusted) mousedown outside it.
 */
function useStableOpen() {
  const [open, setOpen] = useState(false)
  const wrap = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!open) return
    const onMouseDown = (event: MouseEvent) => {
      if (!event.isTrusted) return
      const target = event.target as Element | null
      if (!target || wrap.current?.contains(target) || target.closest?.('.ant-picker-dropdown')) return
      setOpen(false)
    }
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setOpen(false)
    }
    document.addEventListener('mousedown', onMouseDown, true)
    document.addEventListener('keydown', onKeyDown)
    return () => {
      document.removeEventListener('mousedown', onMouseDown, true)
      document.removeEventListener('keydown', onKeyDown)
    }
  }, [open])

  return {
    wrap,
    open,
    close: () => setOpen(false),
    // the picker asks to close on every outside mousedown; only opening is taken from it
    onOpenChange: (next: boolean) => {
      if (next) setOpen(true)
    },
  }
}

export function StableRangePicker(props: RangePickerProps) {
  const { wrap, open, close, onOpenChange } = useStableOpen()
  return (
    <div ref={wrap}>
      <DatePicker.RangePicker
        {...props}
        open={open}
        onOpenChange={onOpenChange}
        onChange={(dates, text) => {
          props.onChange?.(dates, text)
          if (dates?.[0] && dates?.[1]) close()
        }}
      />
    </div>
  )
}

export function StableDatePicker(props: DatePickerProps) {
  const { wrap, open, close, onOpenChange } = useStableOpen()
  return (
    <div ref={wrap}>
      <DatePicker
        {...props}
        open={open}
        onOpenChange={onOpenChange}
        onChange={(date, text) => {
          props.onChange?.(date, text)
          close()
        }}
      />
    </div>
  )
}
