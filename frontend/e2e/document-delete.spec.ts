import { expect, test } from '@playwright/test'

async function login(page: Page, email: string) {
  await page.goto('/login')
  await page.getByRole('button', { name: new RegExp(email.replace('.', '\\.')) }).click()
  await page.locator('button[type="submit"]').click()
  await page.waitForURL((url) => !url.pathname.startsWith('/login'), { timeout: 20_000 })
  await expect(page.locator('.app-shell')).toBeVisible()
}

test('admin can delete documents with selection and verify sidebar consistency', async ({ page }) => {
  await login(page, 'admin@congty.vn')

  // 1. Thanh điều hướng: "Kho tài liệu" đang được chọn và có số đếm tài liệu
  const activeItem = page.locator('.app-sidebar__item--active')
  await expect(activeItem).toHaveCount(1)
  await expect(activeItem).toContainText('Kho tài liệu')
  await expect(activeItem).toHaveAttribute('aria-current', 'page')
  const countBefore = Number(await activeItem.locator('.app-sidebar__count').textContent())
  expect(countBefore).toBeGreaterThan(0)

  // 2. Mục đang chọn nổi bật: chữ trắng trên nền sáng hơn nền thanh điều hướng
  const colors = await activeItem.evaluate((el) => ({
    item: window.getComputedStyle(el).backgroundColor,
    text: window.getComputedStyle(el).color,
    nav: window.getComputedStyle(el.closest('.app-sidebar') as Element).backgroundColor,
  }))
  expect(colors.text).toBe('rgb(255, 255, 255)')
  expect(colors.item).not.toBe(colors.nav)

  // 3. Kiểm tra có thể chọn tài liệu (checkbox)
  const documentRows = page.locator('.ant-table-row').filter({ hasText: 'THESIS-001' })
  await expect(documentRows).toHaveCount(1)
  const firstCheckbox = documentRows.locator('.ant-checkbox-input')
  await firstCheckbox.check()

  // 4. Kiểm tra nút "Xóa đã chọn" hiển thị
  const deleteButton = page.locator('button:has-text("Xóa đã chọn")')
  await expect(deleteButton).toBeVisible()

  // 5. Xóa tài liệu và xác nhận
  await deleteButton.click()
  // Popconfirm xuất hiện
  const popconfirm = page.locator('.ant-popconfirm')
  await expect(popconfirm).toBeVisible()
  await popconfirm.locator('button:has-text("Xóa")').click()

  // 6. Kiểm tra message success
  await expect(page.locator('.ant-message-success')).toContainText('Đã xóa 1 tài liệu')

  // 7. Kiểm tra tài liệu đã biến mất
  await expect(documentRows).toHaveCount(0)

  // 8. Số đếm trên thanh điều hướng giảm đúng 1, khớp với bảng
  await expect(activeItem.locator('.app-sidebar__count')).toHaveText(String(countBefore - 1))
})
