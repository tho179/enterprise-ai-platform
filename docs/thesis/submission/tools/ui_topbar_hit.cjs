// What is on top at the centre of the bell and the user button, on every page,
// and do their popups open with a real mouse click at those coordinates?
const path = require('path')
const { chromium } = require(path.resolve(__dirname, '../../../../frontend/node_modules/playwright-core'))
const BASE = process.env.BASE || 'http://localhost:3000'
const PAGES = ['/dashboard', '/chat', '/search', '/documents', '/reports', '/users', '/ai/monitoring', '/tickets']

;(async () => {
  const browser = await chromium.launch({ channel: 'msedge', headless: true, ignoreDefaultArgs: ['--hide-scrollbars'] })
  const page = await (await browser.newContext({ viewport: { width: Number(process.env.VW || 1910), height: Number(process.env.VH || 1042) } })).newPage()
  page.on('pageerror', (e) => console.log('pageerror:', String(e).slice(0, 160)))
  await page.goto(`${BASE}/login`)
  await page.getByPlaceholder('ten.ban@congty.vn').fill('admin@congty.vn')
  await page.getByPlaceholder('Nhập mật khẩu').fill('Demo@123')
  await page.locator('button[type="submit"]').click()
  await page.waitForURL((u) => !u.pathname.startsWith('/login'))
  for (const route of PAGES) {
    await page.goto(`${BASE}${route}`)
    await page.waitForTimeout(2000)
    const res = await page.evaluate(() => {
      const out = {}
      for (const [name, sel] of [['bell', '[aria-label="Thông báo"]'], ['user', '.topbar__user']]) {
        const el = document.querySelector(sel)
        const r = el.getBoundingClientRect()
        const x = r.left + r.width / 2
        const y = r.top + r.height / 2
        const top = document.elementFromPoint(x, y)
        out[name] = { x: Math.round(x), y: Math.round(y), onTop: el.contains(top) ? 'ok' : `COVERED by ${top && top.tagName}.${top && String(top.className).slice(0, 60)}` }
      }
      return out
    })
    // Real mouse clicks at those points.
    await page.mouse.click(res.bell.x, res.bell.y)
    await page.waitForTimeout(500)
    const bellOpen = await page.locator('.notif-panel').isVisible().catch(() => false)
    await page.keyboard.press('Escape')
    await page.mouse.click(5, 500) // click away
    await page.waitForTimeout(300)
    await page.mouse.click(res.user.x, res.user.y)
    await page.waitForTimeout(500)
    const userOpen = await page.locator('.ant-dropdown:not(.ant-dropdown-hidden) .ant-dropdown-menu').isVisible().catch(() => false)
    await page.keyboard.press('Escape')
    await page.waitForTimeout(300)
    console.log(route.padEnd(15), 'bell', res.bell.onTop, 'opens:', bellOpen, '| user', res.user.onTop, 'opens:', userOpen)
  }
  await browser.close()
})()
