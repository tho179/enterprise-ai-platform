import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { App as AntApp } from 'antd'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { authApi } from '@/api/auth'
import { LoginPage } from '@/pages/LoginPage'

vi.mock('@/api/auth', async (original) => {
  const actual = await original<typeof import('@/api/auth')>()
  return { ...actual, authApi: { ...actual.authApi, forgotPassword: vi.fn() } }
})
vi.mock('@/auth/AuthContext', () => ({ useAuth: () => ({ session: null, login: vi.fn() }) }))

const forgot = vi.mocked(authApi.forgotPassword)

function renderLogin() {
  return render(
    <MemoryRouter>
      <AntApp>
        <LoginPage />
      </AntApp>
    </MemoryRouter>,
  )
}

beforeEach(() => {
  forgot.mockReset()
  vi.stubGlobal(
    'ResizeObserver',
    class {
      observe() {}
      unobserve() {}
      disconnect() {}
    },
  )
  window.matchMedia = vi.fn().mockImplementation((query: string) => ({
    matches: false,
    media: query,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    addListener: vi.fn(),
    removeListener: vi.fn(),
    dispatchEvent: vi.fn(),
    onchange: null,
  }))
})

describe('LoginPage: Quên mật khẩu', () => {
  it('sends a request for the typed address and shows the one answer', async () => {
    forgot.mockResolvedValue('Nếu email thuộc một tài khoản đang hoạt động, quản trị viên sẽ liên hệ.')
    renderLogin()
    fireEvent.change(screen.getByLabelText('Email'), { target: { value: 'nva@congty.vn' } })

    fireEvent.click(screen.getByRole('button', { name: 'Quên mật khẩu?' }))
    const email = await screen.findByLabelText('Email cần đặt lại mật khẩu')
    expect(email).toHaveValue('nva@congty.vn')
    fireEvent.click(screen.getByRole('button', { name: 'Gửi yêu cầu đặt lại mật khẩu' }))

    await waitFor(() => expect(forgot).toHaveBeenCalledWith('nva@congty.vn', ''))
    expect(await screen.findByText('Đã gửi yêu cầu')).toBeInTheDocument()
  })

  it('shows the same answer when the request fails, so nothing is revealed', async () => {
    forgot.mockRejectedValue(new Error('network'))
    renderLogin()

    fireEvent.click(screen.getByRole('button', { name: 'Quên mật khẩu?' }))
    fireEvent.change(await screen.findByLabelText('Email cần đặt lại mật khẩu'), {
      target: { value: 'ai-do@congty.vn' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Gửi yêu cầu đặt lại mật khẩu' }))

    expect(await screen.findByText('Đã gửi yêu cầu')).toBeInTheDocument()
  })
})
