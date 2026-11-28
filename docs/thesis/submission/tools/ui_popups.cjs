// Do popups (Select dropdowns, notification panel, user menu) actually open and
// can an option be chosen?   node ui_popups.cjs [base_url]
const path = require('path')
const { chromium } = require(path.resolve(__dirname, '../../../../frontend/node_modules/playwright-core'))
const BASE = process.argv[2] || 'http://localhost:3000'

async function visible(page, selector) {
  return page.evaluate((sel) => {
    return [...document.querySelectorAll(sel)].some((el) => {
      const r = el.getBoundingClientRect()
      const st = getComputedStyle(el)
      return r.width > 0 && r.height > 0 && st.visibility !== 'hidden' && st.display !== 'none' && Number(st.opacity) > 0.1
    })
  }, selector)
}

;(async () => {
  const browser = await chromium.launch({ channel: 'msedge', headless: true, ignoreDefaultArgs: ['--hide-scrollbars'] })
  const page = await (await browser.newContext({ viewport: { width: Number(process.env.VW || 1600), height: Number(process.env.VH || 900) }, deviceScaleFactor: Number(process.env.DSF || 1) })).newPage()
  page.on('console', (m) => { if (m.type() === 'error') console.log('console.error:', m.text().slice(0, 200)) })
  page.on('pageerror', (e) => console.log('pageerror:', String(e).slice(0, 200)))
  await page.goto(`${BASE}/login`)
  await page.getByPlaceholder('ten.ban@congty.vn').fill('admin@congty.vn')
  await page.getByPlaceholder('Nhập mật khẩu').fill('Demo@123')
  await page.locator('button[type="submit"]').click()
  await page.waitForURL((u) => !u.pathname.startsWith('/login'))
  await page.goto(`${BASE}/documents`)
  await page.waitForTimeout(2500)

  for (const name of ['Danh mục', 'Trạng thái']) {
    const sel = page.locator('.ant-select', { hasText: name }).first()
    await sel.click()
    await page.waitForTimeout(600)
    const open = await visible(page, '.ant-select-dropdown:not(.ant-select-dropdown-hidden)')
    const top = await page.evaluate(() => {
      const d = document.querySelector('.ant-select-dropdown:not(.ant-select-dropdown-hidden)')
      if (!d) return null
      const r = d.getBoundingClientRect()
      const el = document.elementFromPoint(r.left + r.width / 2, r.top + 12)
      return { rect: [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)], topEl: el && `${el.tagName}.${String(el.className).slice(0, 60)}`, z: getComputedStyle(d).zIndex }
    })
    console.log(name, 'dropdown visible:', open, JSON.stringify(top))
    await page.keyboard.press('Escape')
    await page.waitForTimeout(300)
  }
  await page.locator('.topbar button, .topbar [role="button"]').first().screenshot({ path: path.join(process.env.OUT || '.', 'topbar_first.png') }).catch(() => {})
  const bell = page.locator('[aria-label*="hông báo"]').first()
  console.log('bell count', await page.locator('[aria-label*="hông báo"]').count())
  await bell.click().catch((e) => console.log('bell click error', e.message.split('\n')[0]))
  await page.waitForTimeout(600)
  console.log('notification popup visible:', await visible(page, '.ant-popover:not(.ant-popover-hidden), .ant-dropdown:not(.ant-dropdown-hidden), .notif-panel'))
  await page.keyboard.press('Escape')
  const user = page.locator('.topbar__user').first()
  console.log('user count', await page.locator('.topbar__user').count())
  await user.click().catch((e) => console.log('user click error', e.message.split('\n')[0]))
  await page.waitForTimeout(600)
  console.log('user menu visible:', await visible(page, '.ant-dropdown:not(.ant-dropdown-hidden), .ant-popover:not(.ant-popover-hidden)'))
  if (process.env.OUT) await page.screenshot({ path: path.join(process.env.OUT, 'popup_user.png') })
  await browser.close()
})()
