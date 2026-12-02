import { Radio } from 'antd'

interface Choice<T extends string | number> {
  value: T
  label: string
}

/**
 * A short list as a row of buttons instead of a dropdown: every choice is in
 * sight, one click picks it, and nothing can close the list before the click
 * lands (some browser extensions send stray mousedowns that closed dropdowns).
 *
 * With `allLabel`, an extra first button means "no filter" and gives "".
 */
export function ChoiceButtons<T extends string | number>({
  value,
  onChange,
  options,
  allLabel,
  size = 'small',
  ariaLabel,
}: {
  value: T | '' | undefined
  onChange: (value: T | '') => void
  options: Choice<T>[]
  allLabel?: string
  size?: 'small' | 'middle'
  ariaLabel?: string
}) {
  const all: Choice<T | ''>[] = allLabel ? [{ value: '', label: allLabel }] : []
  return (
    <Radio.Group
      size={size}
      className="choice-group"
      optionType="button"
      buttonStyle="solid"
      value={value ?? ''}
      aria-label={ariaLabel}
      onChange={(event) => onChange(event.target.value as T | '')}
      options={[...all, ...options]}
    />
  )
}
