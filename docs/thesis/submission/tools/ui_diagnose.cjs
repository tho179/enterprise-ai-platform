// UI diagnostics on the running app: layout shift while idle and after clicks,
// page-level scrollbars, and invisible layers that swallow clicks.
//   node docs/thesis/submission/tools/ui_diagnose.cjs [base_url] [out_dir]
const path = require('path')
const { chromium } = require(path.resolve(__dirname, '../../../../frontend/node_modules/playwright-core'))

const BASE = process.argv[2] || 'http://localhost:3000'
const OUT = process.argv[3]
const PAGES = ['/dashboard', '/chat', '/search', '/documents', '/documents/upload', '/documents/reviews',
  '/ai/suggestions', '/ai/monitoring', '/reports', '/users', '/leave', '/approvals', '/tickets', '/tickets/queue']

async function login(page, email) {
  await page.goto(`${BASE}/login`)
  await page.getByPlaceholder('ten.ban@congty.vn').fill(email)
  await page.getByPlaceholder('Nhập mật khẩu').fill('Demo@123')
  await page.locator('button[type="submit"]').click()
  await page.waitForURL((url) => !url.pathname.startsWith('/login'), { timeout: 30000 })
}

async function cls(page, ms) {
  return page.evaluate((wait) => new Promise((resolve) => {
    let total = 0
    const sources = []
    const po = new PerformanceObserver((list) => {
      for (const e of list.getEntries()) {
        if (e.hadRecentInput) continue
        total += e.value
        for (const s of e.sources || []) {
          const n = s.node
          if (n && sources.length < 6) sources.push((n.className && String(n.className).slice(0, 60)) || n.nodeName)
        }
      }
    })
    po.observe({ type: 'layout-shift', buffered: false })
    setTimeout(() => { po.disconnect(); resolve({ total: Math.round(total * 1000) / 1000, sources }) }, wait)
  }), ms)
}

async function probe(page) {
  return page.evaluate(() => {
    const de = document.documentElement
    const vw = window.innerWidth
    const vh = window.innerHeight
    const blockers = []
    for (let x = 0.3; x <= 0.9; x += 0.2) {
      for (let y = 0.25; y <= 0.9; y += 0.2) {
        const el = document.elementFromPoint(vw * x, vh * y)
        if (!el) continue
        const st = getComputedStyle(el)
        const r = el.getBoundingClientRect()
        const big = r.width * r.height > vw * vh * 0.3
        const transparent = st.backgroundColor === 'rgba(0, 0, 0, 0)' && !el.textContent.trim()
        if ((st.position === 'fixed' || st.position === 'absolute') && big && transparent) {
          blockers.push(`${el.tagName}.${String(el.className).slice(0, 50)}`)
        }
      }
    }
    // Elements that move by themselves (CSS animations / transitions running now).
    const running = document.getAnimations().map((a) => (a.effect && a.effect.target && String(a.effect.target.className).slice(0, 50)) || '?')
    return {
      pageScroll: de.scrollHeight > de.clientHeight + 1 || document.body.scrollHeight > window.innerHeight + 1,
      hScroll: de.scrollWidth > de.clientWidth + 1,
      blockers: [...new Set(blockers)],
      animations: [...new Set(running)].slice(0, 6),
    }
  })
}

;(async () => {
  const browser = await chromium.launch({ channel: 'msedge', headless: true })
  const vw = Number(process.env.VW || 1440), vh = Number(process.env.VH || 900), dsf = Number(process.env.DSF || 1)
  const page = await (await browser.newContext({ viewport: { width: vw, height: vh }, deviceScaleFactor: dsf })).newPage()
  page.setDefaultTimeout(20000)
  await login(page, 'admin@congty.vn')
  for (const url of PAGES) {
    await page.goto(`${BASE}${url}`)
    await page.waitForTimeout(2500)
    const idle = await cls(page, 2500)
    const info = await probe(page)
    // Click the first few clickable controls in the content area and measure shift.
    const clicks = []
    const targets = page.locator('main button:visible, main .ant-segmented-item:visible, main .ant-tabs-tab:visible, main .ant-table-row:visible, main .ant-select:visible')
    const n = Math.min(await targets.count(), 6)
    for (let i = 0; i < n; i += 1) {
      const t = targets.nth(i)
      const label = ((await t.innerText().catch(() => '')) || '').trim().slice(0, 25)
      if (/xóa|delete|đăng xuất|từ chối|loại|hết hiệu lực|duyệt|nhận|gửi/i.test(label)) continue
      const before = page.url()
      const ok = await t.click({ timeout: 3000, trial: false }).then(() => 'ok').catch((e) => 'BLOCKED ' + String(e.message).split('\n')[0].slice(0, 80))
      const shift = await cls(page, 900)
      clicks.push(`${label || '(icon)'} -> ${ok}${shift.total > 0.01 ? ` shift=${shift.total} ${shift.sources.join(',')}` : ''}`)
      await page.keyboard.press('Escape').catch(() => {})
      if (page.url() !== before) await page.goto(before).then(() => page.waitForTimeout(1500))
    }
    console.log(JSON.stringify({ url, idleShift: idle, ...info, clicks }))
    if (OUT) await page.screenshot({ path: path.join(OUT, url.replace(/\//g, '_') + '.png') })
  }
  await browser.close()
})()
