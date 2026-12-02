import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { App as AntApp } from 'antd'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { toSession } from '@/api/auth'
import type { AuthSession } from '@/api/types'
import { profileApi } from '@/api/profile'
import { RequireAuth } from '@/auth/guards'
import { ChangePasswordForm } from '@/components/account/ChangePasswordForm'

const replaceSession = vi.fn()
let session: Record<string, unknown> | null = null

vi.mock('@/auth/AuthContext', () => ({
  useAuth: () => ({ session, replaceSession, logout: vi.fn() }),
}))
vi.mock('@/api/profile', async (original) => ({
  ...(await original<typeof import('@/api/profile')>()),
  profileApi: { changePassword: vi.fn(), me: vi.fn(), update: vi.fn() },
}))

const base: AuthSession = { id: 'u1', fullName: 'Lê Văn D', email: 'lvd@congty.vn', role: 'EMPLOYEE', accessToken: 't' }

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/change-password" element={<div>trang đổi mật khẩu</div>} />
        <Route
          path="/documents"
          element={
            <RequireAuth>
              <div>kho tài liệu</div>
            </RequireAuth>
          }
        />
      </Routes>
    </MemoryRouter>,
  )
}

describe('account provisioning (ADR 0012)', () => {
  beforeEach(() => {
    // antd's form grid asks for breakpoints; jsdom has no matchMedia.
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
    replaceSession.mockReset()
    vi.mocked(profileApi.changePassword).mockReset()
  })

  it('reads the first-login flag from the login response', () => {
    expect(toSession({ ...base, mustChangePassword: true }).mustChangePassword).toBe(true)
    expect(toSession(base).mustChangePassword).toBe(false)
  })

  it('sends an account with an administrator-set password to the change page', () => {
    session = { ...base, mustChangePassword: true }
    renderAt('/documents')
    expect(screen.getByText('trang đổi mật khẩu')).toBeInTheDocument()
  })

  it('lets other accounts through', () => {
    session = { ...base, mustChangePassword: false }
    renderAt('/documents')
    expect(screen.getByText('kho tài liệu')).toBeInTheDocument()
  })

  it('refuses two different new passwords without calling the server', async () => {
    render(
      <AntApp>
        <ChangePasswordForm />
      </AntApp>,
    )
    fireEvent.change(screen.getByLabelText('Mật khẩu hiện tại'), { target: { value: 'Tam12345' } })
    fireEvent.change(screen.getByLabelText('Mật khẩu mới'), { target: { value: 'Moi123456' } })
    fireEvent.change(screen.getByLabelText('Nhập lại mật khẩu mới'), { target: { value: 'Khac12345' } })
    fireEvent.click(screen.getByRole('button', { name: /Đổi mật khẩu/ }))
    expect(await screen.findByText('Hai mật khẩu mới không khớp.')).toBeInTheDocument()
    expect(profileApi.changePassword).not.toHaveBeenCalled()
  })

  it('refuses a password without digits', async () => {
    render(
      <AntApp>
        <ChangePasswordForm />
      </AntApp>,
    )
    fireEvent.change(screen.getByLabelText('Mật khẩu mới'), { target: { value: 'chicochuthoi' } })
    fireEvent.click(screen.getByRole('button', { name: /Đổi mật khẩu/ }))
    expect(await screen.findByText(/Cần có cả chữ và số/)).toBeInTheDocument()
  })

  it('keeps the new token after a successful change', async () => {
    const next: AuthSession = { ...base, accessToken: 'new', mustChangePassword: false }
    vi.mocked(profileApi.changePassword).mockResolvedValue(next)
    const onChanged = vi.fn()
    render(
      <AntApp>
        <ChangePasswordForm onChanged={onChanged} />
      </AntApp>,
    )
    fireEvent.change(screen.getByLabelText('Mật khẩu hiện tại'), { target: { value: 'Tam12345' } })
    fireEvent.change(screen.getByLabelText('Mật khẩu mới'), { target: { value: 'Moi123456' } })
    fireEvent.change(screen.getByLabelText('Nhập lại mật khẩu mới'), { target: { value: 'Moi123456' } })
    fireEvent.click(screen.getByRole('button', { name: /Đổi mật khẩu/ }))
    await waitFor(() => expect(replaceSession).toHaveBeenCalledWith(next))
    expect(profileApi.changePassword).toHaveBeenCalledWith('Tam12345', 'Moi123456')
    expect(onChanged).toHaveBeenCalledWith(next)
  })
})
