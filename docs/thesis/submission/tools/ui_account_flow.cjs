// End-to-end account provisioning (ADR 0012) in the running app:
// admin creates an account -> first sign-in is forced to change the password ->
// profile page -> admin resets the password -> old session ends.
// Creates kiemthu.e2e@congty.vn; delete it afterwards:
//   docker exec enterprise-ai-platform-postgres-1 psql -U admin -d enterprise_ai_db -c "delete from users where email='kiemthu.e2e@congty.vn'"
const path = require('path')
const { chromium } = require(path.resolve(__dirname, '../../../../frontend/node_modules/playwright-core'))
const BASE = process.env.BASE || 'http://localhost:3000'
const OUT = process.env.SHOTS || ''
const EMAIL = 'kiemthu.e2e@congty.vn'

async function login(page, email, password) {
  await page.goto(`${BASE}/login`)
  await page.getByPlaceholder('ten.ban@congty.vn').fill(email)
  await page.getByPlaceholder('Nhập mật khẩu').fill(password)
  await page.locator('button[type="submit"]').click()
  await page.waitForURL((u) => !u.pathname.startsWith('/login'), { timeout: 15000 })
  await page.waitForTimeout(1200)
}
const shot = (page, name) => (OUT ? page.screenshot({ path: path.join(OUT, `${name}.png`) }) : null)

;(async () => {
  const browser = await chromium.launch({ channel: 'msedge', headless: true })
  const admin = await (await browser.newContext({ viewport: { width: 1600, height: 950 } })).newPage()
  const user = await (await browser.newContext({ viewport: { width: 1600, height: 950 } })).newPage()
  const step = (label, value) => console.log(`${label.padEnd(58)} ${value}`)

  await login(admin, 'admin@congty.vn', 'Demo@123')
  await admin.goto(`${BASE}/users`); await admin.waitForTimeout(1500)
  await admin.getByRole('button', { name: 'Thêm người dùng' }).click()
  const dialog = admin.locator('.ant-modal')
  await dialog.getByLabel('Họ và tên').fill('Kiểm Thử E2E')
  await dialog.getByLabel('Email').fill(EMAIL)
  await dialog.getByLabel('Chức vụ').fill('Thực tập sinh')
  await dialog.getByLabel('Mật khẩu tạm').fill('Tam12345')
  await shot(admin, '1_admin_create')
  await admin.getByRole('button', { name: 'Tạo tài khoản' }).click()
  await admin.waitForTimeout(1500)
  const row = admin.locator('.ant-table-row', { hasText: EMAIL })
  step('admin: tài khoản mới có trong bảng', await row.count())
  step('admin: nhãn "Chờ đổi mật khẩu"', await row.getByText('Chờ đổi mật khẩu').count())

  await login(user, EMAIL, 'Tam12345')
  step('nhân viên: sau đăng nhập đầu tiên ở', new URL(user.url()).pathname)
  await shot(user, '2_first_login')
  await user.goto(`${BASE}/documents`); await user.waitForTimeout(800)
  step('nhân viên: thử vào /documents, bị đưa về', new URL(user.url()).pathname)
  await user.getByLabel('Mật khẩu được cấp').fill('Tam12345')
  await user.getByLabel('Mật khẩu mới', { exact: true }).fill('Moi123456')
  await user.getByLabel('Nhập lại mật khẩu mới').fill('Moi123456')
  await user.getByRole('button', { name: 'Lưu mật khẩu và vào hệ thống' }).click()
  await user.waitForURL((u) => u.pathname !== '/change-password', { timeout: 10000 })
  await user.waitForTimeout(1200)
  step('nhân viên: đổi xong, vào', new URL(user.url()).pathname)

  await user.locator('.topbar__user').click(); await user.waitForTimeout(600)
  step('ngăn Tài khoản: chức vụ', await user.locator('.account-panel__job').innerText().catch(() => '(không có)'))
  await user.getByRole('button', { name: 'Hồ sơ cá nhân' }).click(); await user.waitForTimeout(1200)
  step('hồ sơ: url', new URL(user.url()).pathname)
  await user.getByPlaceholder('Ví dụ: 0912 345 678').fill('0912 345 678')
  await user.locator('.profile-phone').getByRole('button', { name: 'Lưu' }).click(); await user.waitForTimeout(800)
  step('hồ sơ: thông báo khi lưu SĐT', await user.locator('.ant-message-notice').innerText().catch(() => '(không có)'))
  await shot(user, '3_profile')
  step('hồ sơ: còn ô mật khẩu trên trang?', await user.getByLabel('Mật khẩu hiện tại').count())
  await user.locator('main').getByRole('button', { name: 'Đổi mật khẩu' }).click(); await user.waitForTimeout(600)
  step('hồ sơ: bấm "Đổi mật khẩu" mở hộp thoại', await user.locator('.ant-modal').getByLabel('Mật khẩu hiện tại').count())
  await shot(user, '3b_password_modal')
  await user.locator('.ant-modal-close').click(); await user.waitForTimeout(400)
  await user.locator('.topbar__user').click(); await user.waitForTimeout(600)
  await user.locator('.ant-drawer-open').getByRole('button', { name: 'Đổi mật khẩu' }).click(); await user.waitForTimeout(600)
  step('ngăn Tài khoản: "Đổi mật khẩu" mở hộp thoại', await user.locator('.ant-modal').getByLabel('Mật khẩu hiện tại').count())
  await user.locator('.ant-modal-close').click(); await user.waitForTimeout(400)

  await admin.reload(); await admin.waitForTimeout(1500)
  await admin.locator('.ant-table-row', { hasText: EMAIL }).getByRole('button', { name: /Quản lý/ }).click()
  await admin.waitForTimeout(600)
  step('admin: ngăn Quản lý tài khoản mở', await admin.locator('.ant-drawer-open .user-drawer__name').innerText())
  await shot(admin, '4_admin_drawer')
  await admin.getByRole('button', { name: 'Đặt lại mật khẩu' }).click(); await admin.waitForTimeout(400)
  await admin.locator('.ant-modal-confirm').getByRole('button', { name: 'Đặt lại' }).click()
  await admin.waitForTimeout(1200)
  const temp = await admin.locator('[aria-label="Mật khẩu tạm"]').innerText()
  step('admin: mật khẩu tạm hiện một lần, độ dài', temp.length)
  await shot(admin, '5_temp_password')

  await user.goto(`${BASE}/documents`); await user.waitForTimeout(1500)
  step('nhân viên: phiên cũ sau khi bị reset, ở', new URL(user.url()).pathname)
  await login(user, EMAIL, temp)
  step('nhân viên: đăng nhập bằng mật khẩu tạm, ở', new URL(user.url()).pathname)
  await browser.close()
})()
