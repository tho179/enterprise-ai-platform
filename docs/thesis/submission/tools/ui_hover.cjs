// Hover the row actions of the documents table and the topbar user button, move the
// mouse a little, and record layout shift, page scroll size and repeated changes.
const path = require('path')
const { chromium } = require(path.resolve(__dirname, '../../../../frontend/node_modules/playwright-core'))
const BASE = process.env.BASE || 'http://localhost:3000'

;(async () => {
  const browser = await chromium.launch({ channel: 'msedge', headless: true, ignoreDefaultArgs: ['--hide-scrollbars'] })
  const ctx = await browser.newContext({ viewport: { width: Number(process.env.VW || 1910), height: Number(process.env.VH || 1042) } })
  await ctx.addInitScript(() => {
    window.__shift = 0
    window.__sources = []
    new PerformanceObserver((list) => {
      for (const e of list.getEntries()) {
        if (e.hadRecentInput) continue
        window.__shift += e.value
        for (const s of e.sources || []) if (window.__sources.length < 8) window.__sources.push(s.node && (String(s.node.className).slice(0, 50) || s.node.nodeName))
      }
    }).observe({ type: 'layout-shift', buffered: true })
    // Count how often the document size or the content width changes (a loop = jitter).
    window.__changes = 0
    let last = ''
    const tick = () => {
      const de = document.documentElement
      const c = document.querySelector('.app-content')
      const sig = `${de.scrollWidth}x${de.scrollHeight}|${c ? c.clientWidth : 0}`
      if (sig !== last) { window.__changes += 1; last = sig }
      requestAnimationFrame(tick)
    }
    requestAnimationFrame(tick)
  })
  const page = await ctx.newPage()
  await page.goto(`${BASE}/login`)
  await page.getByPlaceholder('ten.ban@congty.vn').fill('admin@congty.vn')
  await page.getByPlaceholder('Nhập mật khẩu').fill('Demo@123')
  await page.locator('button[type="submit"]').click()
  await page.waitForURL((u) => !u.pathname.startsWith('/login'))
  await page.goto(`${BASE}/documents`)
  await page.waitForTimeout(2500)
  const measure = async (label, locator) => {
    await page.evaluate(() => { window.__shift = 0; window.__sources = []; window.__changes = 0 })
    const box = await locator.boundingBox()
    for (let i = 0; i < 12; i += 1) {
      await page.mouse.move(box.x + box.width / 2 + (i % 3) - 1, box.y + box.height / 2 + (i % 2))
      await page.waitForTimeout(120)
    }
    const r = await page.evaluate(() => ({
      shift: Math.round(window.__shift * 1000) / 1000,
      sources: window.__sources,
      sizeChanges: window.__changes,
      pageScroll: `${document.documentElement.scrollWidth}x${document.documentElement.scrollHeight} vs ${innerWidth}x${innerHeight}`,
    }))
    console.log(label.padEnd(18), JSON.stringify(r))
  }
  await measure('row PDF button', page.locator('.ant-table-row').first().locator('button').first())
  await measure('row Xem button', page.locator('.ant-table-row').first().locator('button').nth(1))
  await measure('row title', page.locator('.ant-table-row').nth(1).locator('td').nth(1))
  await measure('Cập nhật cell', page.locator('.ant-table-row').nth(2).locator('td').nth(5))
  await measure('topbar user', page.locator('.topbar__user'))
  await measure('topbar bell', page.locator('[aria-label="Thông báo"]'))
  await browser.close()
})()
