// Layout shift from the moment a page opens (data loading included), per route,
// and whether the content column's width changes (scrollbar appearing/disappearing).
//   VW=1366 VH=768 node docs/thesis/submission/tools/ui_load_shift.cjs [base_url]
const path = require('path')
const { chromium } = require(path.resolve(__dirname, '../../../../frontend/node_modules/playwright-core'))

const BASE = process.argv[2] || 'http://localhost:3000'
const PAGES = ['/dashboard', '/chat', '/search', '/documents', '/documents/upload', '/documents/reviews',
  '/ai/suggestions', '/ai/monitoring', '/reports', '/users', '/leave', '/approvals', '/tickets', '/tickets/queue']

;(async () => {
  const browser = await chromium.launch({ channel: 'msedge', headless: true, ignoreDefaultArgs: ['--hide-scrollbars'] })
  const context = await browser.newContext({
    viewport: { width: Number(process.env.VW || 1366), height: Number(process.env.VH || 768) },
    deviceScaleFactor: Number(process.env.DSF || 1),
  })
  // Record shifts and content-width changes from the first paint of every document.
  await context.addInitScript(() => {
    window.__shifts = []
    window.__widths = []
    new PerformanceObserver((list) => {
      for (const e of list.getEntries()) {
        if (e.hadRecentInput) continue
        const src = (e.sources || []).map((s) => (s.node && s.node.className && String(s.node.className).slice(0, 40)) || (s.node && s.node.nodeName) || '?')
        window.__shifts.push({ v: Math.round(e.value * 1000) / 1000, src: src.slice(0, 3) })
      }
    }).observe({ type: 'layout-shift', buffered: true })
    const sample = () => {
      const el = document.querySelector('.app-content')
      if (el) {
        const w = el.clientWidth
        const last = window.__widths[window.__widths.length - 1]
        if (w !== last) window.__widths.push(w)
      }
      requestAnimationFrame(sample)
    }
    requestAnimationFrame(sample)
  })
  const page = await context.newPage()
  await page.goto(`${BASE}/login`)
  await page.getByPlaceholder('ten.ban@congty.vn').fill('admin@congty.vn')
  await page.getByPlaceholder('Nhập mật khẩu').fill('Demo@123')
  await page.locator('button[type="submit"]').click()
  await page.waitForURL((url) => !url.pathname.startsWith('/login'), { timeout: 30000 })
  for (const url of PAGES) {
    // Client-side navigation, as a user clicking the sidebar would do.
    await page.evaluate(() => { window.__shifts = []; window.__widths = [] })
    await page.evaluate((u) => { window.history.pushState({}, '', u); window.dispatchEvent(new PopStateEvent('popstate')) }, url)
    await page.waitForTimeout(3000)
    const r = await page.evaluate(() => ({ shifts: window.__shifts, widths: window.__widths }))
    const total = Math.round(r.shifts.reduce((s, x) => s + x.v, 0) * 1000) / 1000
    console.log(JSON.stringify({ url, total, widths: r.widths, top: r.shifts.sort((a, b) => b.v - a.v).slice(0, 3) }))
  }
  await browser.close()
})()
