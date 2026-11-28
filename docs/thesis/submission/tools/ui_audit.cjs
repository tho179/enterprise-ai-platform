// Full UI audit on the running app: every button, link, tab, select and input on
// every page, for every role. Writes are blocked at the network (POST/PUT/PATCH/
// DELETE return 418 except login), so even "Xóa" or "Gửi" change no data.
//   node ui_audit.cjs <out.json> [base_url]
// Env: VW, VH (viewport), ROLES (comma list of emails)
const fs = require('fs')
const path = require('path')
const { chromium } = require(path.resolve(__dirname, '../../../../frontend/node_modules/playwright-core'))

const OUT = process.argv[2] || 'ui_audit.json'
const BASE = process.argv[3] || 'http://localhost:3000'
const ROLES = (process.env.ROLES || 'admin@congty.vn,manager@congty.vn,nva@congty.vn,it@congty.vn').split(',')
const SKIP = /đăng xuất|logout/i
const MAX_PER_PAGE = Number(process.env.MAX_PER_PAGE || 45)

const CANDIDATES = [
  'main button', 'main a[href]', 'main [role="tab"]', 'main [role="radio"]', 'main .ant-segmented-item',
  'main .ant-select', 'main input:not([type="hidden"]):not([type="file"]):not([type="checkbox"]):not([type="radio"])',
  'main textarea', 'main .ant-picker', 'main .ant-checkbox-wrapper', 'main .ant-switch',
  '.topbar button', '.topbar input',
].join(',')

async function login(page, email) {
  await page.goto(`${BASE}/login`)
  await page.getByPlaceholder('ten.ban@congty.vn').fill(email)
  await page.getByPlaceholder('Nhập mật khẩu').fill('Demo@123')
  await page.locator('button[type="submit"]').click()
  await page.waitForURL((u) => !u.pathname.startsWith('/login'), { timeout: 30000 })
  await page.waitForTimeout(1500)
}

async function enumerate(page) {
  return page.evaluate((sel) => {
    const seen = new Map()
    const out = []
    const els = [...document.querySelectorAll(sel)]
    for (const el of els) {
      // An input inside an antd Select is driven by the Select itself.
      if (el.matches('input') && el.closest('.ant-select, .ant-picker')) continue
      if (el.closest('.ant-select') && !el.matches('.ant-select')) continue
      if (el.matches('button') && el.closest('.ant-segmented-item')) continue
      const r = el.getBoundingClientRect()
      const st = getComputedStyle(el)
      if (r.width < 2 || r.height < 2 || st.visibility === 'hidden' || st.display === 'none') continue
      const kind = el.matches('.ant-select') ? 'select'
        : el.matches('.ant-picker') ? 'picker'
          : el.matches('input, textarea') ? 'input'
            : el.matches('.ant-checkbox-wrapper') ? 'checkbox'
              : el.matches('.ant-switch') ? 'switch'
                : el.matches('a') ? 'link' : 'button'
      const label = (el.getAttribute('aria-label') || el.innerText || el.getAttribute('placeholder')
        || el.querySelector('input')?.getAttribute('placeholder') || el.getAttribute('title') || el.className || '')
        .toString().replace(/\s+/g, ' ').trim().slice(0, 50)
      const key = `${kind}:${label}`
      const n = (seen.get(key) || 0) + 1
      seen.set(key, n)
      if (n > 2) continue // repeated table actions: the first two are enough
      out.push({ index: els.indexOf(el), kind, label, key, nth: n })
    }
    return out
  }, CANDIDATES)
}

async function signature(page) {
  return page.evaluate(() => {
    const vis = (s) => [...document.querySelectorAll(s)].filter((e) => {
      const r = e.getBoundingClientRect(); const st = getComputedStyle(e)
      return r.width > 0 && r.height > 0 && st.visibility !== 'hidden' && st.display !== 'none' && Number(st.opacity) > 0.05
    }).length
    const main = document.querySelector('main')
    return {
      url: location.pathname + location.search,
      modal: vis('.ant-modal-wrap .ant-modal'),
      drawer: vis('.ant-drawer-open .ant-drawer-section, .ant-drawer-open .ant-drawer-content'),
      mask: vis('.ant-drawer-mask, .ant-modal-mask'),
      popup: vis('.ant-select-dropdown:not(.ant-select-dropdown-hidden), .ant-dropdown:not(.ant-dropdown-hidden), .ant-popover:not(.ant-popover-hidden), .ant-picker-dropdown:not(.ant-picker-dropdown-hidden)'),
      message: vis('.ant-message-notice, .ant-notification-notice'),
      errors: vis('.ant-form-item-explain-error'),
      text: main ? main.innerText.length : 0,
    }
  })
}

async function closeAll(page) {
  for (let i = 0; i < 2; i += 1) {
    await page.keyboard.press('Escape').catch(() => {})
    await page.waitForTimeout(150)
  }
  for (const sel of ['.ant-drawer-open .ant-drawer-close', '.ant-modal-wrap .ant-modal-close']) {
    const loc = page.locator(sel)
    if (await loc.count()) await loc.first().click({ timeout: 1500 }).catch(() => {})
  }
  await page.waitForTimeout(200)
}

;(async () => {
  const browser = await chromium.launch({ channel: 'msedge', headless: true, ignoreDefaultArgs: ['--hide-scrollbars'] })
  const report = []
  for (const email of ROLES) {
    const ctx = await browser.newContext({ viewport: { width: Number(process.env.VW || 1910), height: Number(process.env.VH || 1042) } })
    await ctx.addInitScript(() => {
      window.__shift = 0
      new PerformanceObserver((list) => {
        for (const e of list.getEntries()) if (!e.hadRecentInput) window.__shift += e.value
      }).observe({ type: 'layout-shift', buffered: true })
    })
    const page = await ctx.newPage()
    page.setDefaultTimeout(8000)
    const log = { console: [], api: [], writes: [] }
    page.on('console', (m) => { if (m.type() === 'error') log.console.push(m.text().slice(0, 160)) })
    page.on('pageerror', (e) => log.console.push('pageerror: ' + String(e).slice(0, 160)))
    page.on('response', (r) => {
      const u = new URL(r.url())
      if (u.pathname.startsWith('/api') && r.status() >= 400 && r.status() !== 418) log.api.push(`${r.request().method()} ${u.pathname} ${r.status()}`)
    })
    await login(page, email)
    // Block every write except login from here on.
    await page.route('**/api/**', (route) => {
      const req = route.request()
      if (req.method() !== 'GET' && !req.url().includes('/api/auth/login')) {
        log.writes.push(`${req.method()} ${new URL(req.url()).pathname}`)
        return route.fulfill({ status: 418, contentType: 'application/json', body: '{"message":"audit: ghi bị chặn"}' })
      }
      return route.continue()
    })
    const routes = await page.evaluate(() => [...document.querySelectorAll('.app-sidebar__nav a[href]')].map((a) => a.getAttribute('href')))
    if (routes.includes('/documents')) routes.push('__document_detail__')
    for (const route of routes) {
      let target = route
      if (route === '__document_detail__') {
        await page.goto(`${BASE}/documents`); await page.waitForTimeout(2000)
        await page.locator('.ant-table-row').first().click()
        await page.waitForTimeout(1500)
        target = new URL(page.url()).pathname
      }
      const entry = { role: email, route: target, items: [], console: [], api: [], writes: [] }
      log.console = []; log.api = []; log.writes = []
      await page.goto(`${BASE}${target}`)
      await page.waitForTimeout(2200)
      const items = (await enumerate(page)).slice(0, MAX_PER_PAGE)
      for (const item of items) {
        if (SKIP.test(item.label)) continue
        // Re-find the element (the page may have been reloaded).
        let fresh = await enumerate(page)
        let match = fresh.find((f) => f.key === item.key && f.nth === item.nth)
        if (!match) {
          await page.goto(`${BASE}${target}`); await page.waitForTimeout(1800)
          fresh = await enumerate(page)
          match = fresh.find((f) => f.key === item.key && f.nth === item.nth)
        }
        if (!match) { entry.items.push({ ...item, result: 'NOT FOUND after reload' }); continue }
        const loc = page.locator(CANDIDATES).nth(match.index)
        const state = await loc.evaluate((el) => {
          const r = el.getBoundingClientRect()
          const x = r.left + r.width / 2; const y = r.top + r.height / 2
          const inView = y > 0 && y < innerHeight && x > 0 && x < innerWidth
          const top = inView ? document.elementFromPoint(x, y) : null
          const disabled = el.matches(':disabled, .ant-select-disabled, .ant-btn-disabled, [aria-disabled="true"]') || !!el.querySelector(':disabled')
          return { disabled, covered: inView && top && !el.contains(top) && !top.contains(el) ? `${top.tagName}.${String(top.className).slice(0, 40)}` : null }
        }).catch(() => ({ disabled: false, covered: null }))
        if (state.disabled) { entry.items.push({ ...item, result: 'disabled' }); continue }
        await loc.scrollIntoViewIfNeeded().catch(() => {})
        await page.evaluate(() => { window.__shift = 0 })
        const before = await signature(page)
        const writesBefore = log.writes.length
        let result = 'ok'
        try {
          if (item.kind === 'input') {
            await loc.fill('kiểm tra 123')
            const v = await loc.inputValue()
            result = v.includes('kiểm tra') ? 'typed' : `TYPING FAILED (value="${v}")`
            await loc.fill('')
          } else if (item.kind === 'select') {
            await loc.click()
            await page.waitForTimeout(400)
            const open = (await signature(page)).popup > 0
            if (!open) result = 'SELECT DID NOT OPEN'
            else {
              await page.keyboard.press('ArrowDown'); await page.keyboard.press('Enter')
              await page.waitForTimeout(300)
              result = 'opened+chose'
            }
          } else if (item.kind === 'picker') {
            await loc.click(); await page.waitForTimeout(400)
            result = (await signature(page)).popup > 0 ? 'picker opened' : 'PICKER DID NOT OPEN'
          } else {
            await loc.click({ timeout: 4000 })
            await page.waitForTimeout(700)
            const after = await signature(page)
            const effects = []
            if (after.url !== before.url) effects.push(`nav→${after.url}`)
            if (after.modal > before.modal) effects.push('modal')
            if (after.drawer > before.drawer) effects.push('drawer')
            if (after.popup > before.popup) effects.push('popup')
            if (after.message > before.message) effects.push('message')
            if (after.errors > before.errors) effects.push('validation')
            if (log.writes.length > writesBefore) effects.push(`write:${log.writes.slice(writesBefore).join('|')}`)
            if (!effects.length && after.text !== before.text) effects.push('content changed')
            result = effects.length ? effects.join(',') : 'NO VISIBLE EFFECT'
          }
        } catch (e) {
          result = `CLICK FAILED: ${String(e.message).split('\n')[0].slice(0, 90)}`
        }
        const shift = await page.evaluate(() => Math.round(window.__shift * 1000) / 1000)
        entry.items.push({ ...item, result, covered: state.covered, shift: shift > 0.02 ? shift : undefined })
        const now = await signature(page)
        if (now.url !== before.url) { await page.goto(`${BASE}${target}`); await page.waitForTimeout(1500) }
        else if (now.modal || now.drawer || now.popup) await closeAll(page)
        // Anything left open (drawer, modal, mask) would cover the next control.
        let left = await signature(page)
        if (left.modal || left.drawer || left.popup || left.mask) { await closeAll(page); left = await signature(page) }
        if (left.modal || left.drawer || left.mask) { await page.goto(`${BASE}${target}`); await page.waitForTimeout(1500) }
      }
      entry.console = [...new Set(log.console)]
      entry.api = [...new Set(log.api)]
      entry.writes = [...new Set(log.writes)]
      report.push(entry)
      const bad = entry.items.filter((i) => /FAILED|DID NOT|NOT FOUND|NO VISIBLE/.test(i.result) || i.covered || i.shift)
      console.log(`${email.padEnd(18)} ${target.padEnd(34)} items=${entry.items.length} issues=${bad.length} consoleErr=${entry.console.length} apiErr=${entry.api.length}`)
      fs.writeFileSync(OUT, JSON.stringify(report, null, 1))
    }
    await ctx.close()
  }
  await browser.close()
})()
