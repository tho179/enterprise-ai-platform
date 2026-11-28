// Simulate an extension that sends stray mousedown events to the page right after
// a click: does the notification drawer stay open, does the user dropdown?
// Then sign out from the sidebar.
const path = require('path')
const { chromium } = require(path.resolve(__dirname, '../../../../frontend/node_modules/playwright-core'))
const BASE = process.env.BASE || 'http://localhost:3000'

;(async () => {
  const browser = await chromium.launch({ channel: 'msedge', headless: true })
  const page = await (await browser.newContext({ viewport: { width: 1910, height: 1042 } })).newPage()
  await page.goto(`${BASE}/login`)
  await page.getByPlaceholder('ten.ban@congty.vn').fill('admin@congty.vn')
  await page.getByPlaceholder('Nhập mật khẩu').fill('Demo@123')
  await page.locator('button[type="submit"]').click()
  await page.waitForURL((u) => !u.pathname.startsWith('/login'))
  await page.goto(`${BASE}/documents`)
  await page.waitForTimeout(2000)
  const stray = () => page.evaluate(() => {
    for (const type of ['pointerdown', 'mousedown', 'mouseup', 'click']) {
      document.body.dispatchEvent(new MouseEvent(type, { bubbles: true, clientX: 5, clientY: 5 }))
    }
  })

  await page.locator('[aria-label="Thông báo"]').click()
  await page.waitForTimeout(400)
  await stray()
  await page.waitForTimeout(500)
  console.log('notifications drawer open after stray events:', await page.locator('.ant-drawer-open .notif-panel').isVisible())
  await page.locator('.ant-drawer-close').click()
  await page.waitForTimeout(500)

  await page.locator('.topbar__user').click()
  await page.waitForTimeout(400)
  await stray()
  await page.waitForTimeout(500)
  console.log('account drawer open after stray events:', await page.locator('.ant-drawer-open .account-panel').isVisible().catch(() => false))
  await page.locator('.ant-drawer-open .ant-drawer-close').click()
  await page.waitForTimeout(500)

  console.log('sidebar account shows:', (await page.locator('.app-sidebar__who').innerText()).replace(/\n/g, ' / '))
  await page.locator('.app-sidebar__logout').click()
  await page.waitForURL((u) => u.pathname.startsWith('/login'), { timeout: 10000 }).catch(() => {})
  console.log('after sidebar logout, url =', new URL(page.url()).pathname)
  await browser.close()
})()
