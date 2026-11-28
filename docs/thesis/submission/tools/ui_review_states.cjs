// Document states and review in the running app (ADR 0003, 0013), without writing data:
// list tags and counts, filter buttons (also after stray clicks), sidebar "Kiểm duyệt",
// dashboard tiles, and the self-approval confirmation on the review page (cancelled).
//   node ui_review_states.cjs [screenshot_dir]
const path = require('path')
const { chromium } = require(path.resolve(__dirname, '../../../../frontend/node_modules/playwright-core'))
const BASE = process.env.BASE || 'http://localhost:3000'
const SHOTS = process.argv[2] || ''

async function login(page, email) {
  await page.goto(`${BASE}/login`)
  await page.getByPlaceholder('ten.ban@congty.vn').fill(email)
  await page.getByPlaceholder('Nhập mật khẩu').fill('Demo@123')
  await page.locator('button[type="submit"]').click()
  await page.waitForURL((u) => !u.pathname.startsWith('/login'))
  await page.waitForTimeout(1200)
}
const line = (label, value) => console.log(`${label.padEnd(52)} ${typeof value === 'string' ? value : JSON.stringify(value)}`)

;(async () => {
  const browser = await chromium.launch({ channel: 'msedge', headless: true, ignoreDefaultArgs: ['--hide-scrollbars'] })
  for (const email of ['admin@congty.vn', 'manager@congty.vn', 'nva@congty.vn']) {
    const page = await (await browser.newContext({ viewport: { width: 1903, height: 1040 } })).newPage()
    const errors = []
    page.on('pageerror', (e) => errors.push(String(e)))
    page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text().slice(0, 160)) })
    page.on('request', (r) => { if (r.method() !== 'GET' && !r.url().includes('/auth/login')) errors.push('WRITE ' + r.method() + ' ' + r.url()) })
    await login(page, email)
    console.log(`\n== ${email}`)
    line('thanh bên, nhóm Kiểm duyệt', await page.locator('.app-sidebar__nav a', { hasText: /Duyệt tài liệu|Đề xuất|Giám sát AI/ }).allInnerTexts().then((t) => t.map((x) => x.replace(/\n/g, ' '))))
    const tiles = await page.locator('main .kpi-card').evaluateAll((cards) => cards.map((c) => c.innerText.split('\n').slice(0, 2).join(': ')))
    line('Tổng quan: thẻ số liệu', tiles)

    await page.goto(`${BASE}/documents`); await page.waitForTimeout(2000)
    line('Kho: thẻ số liệu', await page.locator('main .kpi-card').evaluateAll((cards) => cards.map((c) => c.innerText.split('\n').slice(0, 2).join(': '))))
    line('Kho: nút lọc trạng thái', await page.locator('main .filter-row').first().locator('.ant-radio-button-wrapper').allInnerTexts())
    const pendingRow = page.locator('.ant-table-row', { hasText: 'Chờ duyệt' })
    line('Kho: số dòng mang nhãn "Chờ duyệt"', await pendingRow.count())
    const chip = page.locator('main .filter-row').first().locator('.ant-radio-button-wrapper', { hasText: 'Chờ duyệt' })
    if (await chip.count()) {
      await chip.click()
      await page.evaluate(() => { for (const t of ['pointerdown', 'mousedown', 'mouseup', 'click']) document.body.dispatchEvent(new MouseEvent(t, { bubbles: true, clientX: 5, clientY: 5 })) })
      await page.waitForTimeout(500)
      line('Kho: lọc "Chờ duyệt" (sau click lạc)', `${await page.locator('.ant-table-row').count()} dòng, url ${new URL(page.url()).search}`)
      if (SHOTS && email.startsWith('admin')) await page.screenshot({ path: path.join(SHOTS, 'docs_pending_filter.png') })
    }

    if (!email.startsWith('nva')) {
      await page.goto(`${BASE}/documents/reviews`); await page.waitForTimeout(1500)
      const rows = page.locator('.ant-table-row')
      line('Duyệt: số phiên bản chờ', await rows.count())
      const self = page.getByRole('button', { name: 'Tự duyệt' })
      line('Duyệt: nút "Tự duyệt" (bản của mình)', await self.count())
      if (await self.count()) {
        await self.first().click(); await page.waitForTimeout(500)
        line('Duyệt: hộp xác nhận tự duyệt', await page.locator('.ant-modal-confirm-title').innerText().catch(() => '(không mở)'))
        if (SHOTS) await page.screenshot({ path: path.join(SHOTS, `review_confirm_${email.split('@')[0]}.png`) })
        await page.locator('.ant-modal-confirm').getByRole('button', { name: 'Hủy' }).click(); await page.waitForTimeout(300)
      }
    }
    line('lỗi / lệnh ghi', errors)
  }
  await browser.close()
})()
