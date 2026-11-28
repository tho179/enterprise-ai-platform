// Simulate a browser extension that shows a floating button at the right edge of the
// hovered element (absolute, appended to body) and removes it when the mouse leaves.
const path = require('path')
const { chromium } = require(path.resolve(__dirname, '../../../../frontend/node_modules/playwright-core'))
;(async () => {
  const b = await chromium.launch({ channel: 'msedge', headless: true, ignoreDefaultArgs: ['--hide-scrollbars'] })
  const ctx = await b.newContext({ viewport: { width: 1903, height: 1040 } })
  const p = await ctx.newPage()
  await p.goto('http://localhost:3000/login')
  await p.getByPlaceholder('ten.ban@congty.vn').fill('admin@congty.vn')
  await p.getByPlaceholder('Nhập mật khẩu').fill('Demo@123')
  await p.locator('button[type="submit"]').click()
  await p.waitForURL((u) => !u.pathname.startsWith('/login'))
  await p.goto('http://localhost:3000/documents'); await p.waitForTimeout(2500)
  await p.evaluate(() => {
    let bubble = null
    document.addEventListener('mouseover', (e) => {
      const row = e.target.closest && e.target.closest('tr')
      if (!row) { bubble?.remove(); bubble = null; return }
      const r = row.getBoundingClientRect()
      bubble?.remove()
      bubble = document.createElement('div')
      Object.assign(bubble.style, { position: 'absolute', left: `${innerWidth - 30}px`, top: `${r.top + window.scrollY}px`, width: '48px', height: '40px', background: '#4af' })
      document.body.appendChild(bubble)
    })
    window.__rects = []
    const tick = () => {
      const btn = document.querySelector('.ant-table-row button')
      window.__rects.push(`${Math.round(btn.getBoundingClientRect().x)}|${document.documentElement.scrollWidth}x${document.documentElement.scrollHeight}`)
      requestAnimationFrame(tick)
    }
    requestAnimationFrame(tick)
  })
  const box = await p.locator('.ant-table-row').first().locator('button').first().boundingBox()
  await p.evaluate(() => { window.__rects = [] })
  await p.mouse.move(box.x + box.width / 2, box.y + box.height / 2, { steps: 4 })
  for (let i = 0; i < 10; i++) { await p.mouse.move(box.x + box.width / 2 + (i % 2), box.y + box.height / 2); await p.waitForTimeout(100) }
  const rects = await p.evaluate(() => window.__rects)
  console.log('distinct button x | page size:', [...new Set(rects)], 'frames:', rects.length)
  await b.close()
})()
