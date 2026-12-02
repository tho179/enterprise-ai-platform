import { fireEvent, render, waitFor } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { StableRangePicker } from './StablePicker'

// the calendar popup measures itself; jsdom has no ResizeObserver
globalThis.ResizeObserver ??= class {
  observe() {}
  unobserve() {}
  disconnect() {}
} as unknown as typeof ResizeObserver

function dropdownOpen() {
  const dropdown = document.querySelector('.ant-picker-dropdown')
  // closing plays a leave animation first; jsdom never ends it, so "-leave" counts as closed
  return !!dropdown && !/ant-picker-dropdown-hidden|-leave/.test(dropdown.className)
}

describe('StableRangePicker', () => {
  it('stays open after a synthetic mousedown and closes on Escape', async () => {
    const { container } = render(<StableRangePicker />)
    const input = container.querySelector('input') as HTMLInputElement

    fireEvent.mouseDown(input)
    fireEvent.click(input)
    await waitFor(() => expect(dropdownOpen()).toBe(true))

    // what a browser extension sends right after the click (isTrusted is false)
    fireEvent.mouseDown(document.body)
    await new Promise((resolve) => setTimeout(resolve, 50))
    expect(dropdownOpen()).toBe(true)

    fireEvent.keyDown(document, { key: 'Escape' })
    await waitFor(() => expect(dropdownOpen()).toBe(false))
  })
})
