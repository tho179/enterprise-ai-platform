// Chat tabs: switch tabs (empty conversation, then a started one with the
// confirmation) and measure layout shift of the chat area.
//   node ui_chat_tabs.cjs <out_dir>
const path = require('path')
const { chromium } = require(path.resolve(__dirname, '../../../../frontend/node_modules/playwright-core'))
const BASE = process.env.BASE || 'http://localhost:3000'
const OUT = process.argv[2]

;(async () => {
  const browser = await chromium.launch({ channel: 'msedge', headless: true, ignoreDefaultArgs: ['--hide-scrollbars'] })
  const ctx = await browser.newContext({ viewport: { width: Number(process.env.VW || 1910), height: Number(process.env.VH || 1042) } })
  await ctx.addInitScript(() => {
    window.__shift = 0
    new PerformanceObserver((list) => {
      for (const e of list.getEntries()) if (!e.hadRecentInput) window.__shift += e.value
    }).observe({ type: 'layout-shift', buffered: true })
  })
  const page = await ctx.newPage()
  await page.goto(`${BASE}/login`)
  await page.getByPlaceholder('ten.ban@congty.vn').fill('admin@congty.vn')
  await page.getByPlaceholder('Nhập mật khẩu').fill('Demo@123')
  await page.locator('button[type="submit"]').click()
  await page.waitForURL((u) => !u.pathname.startsWith('/login'))
  await page.goto(`${BASE}/chat`)
  await page.waitForTimeout(2500)
  await page.getByRole('button', { name: /Cuộc trò chuyện mới/ }).first().click()
  await page.waitForTimeout(800)
  const box = () => page.evaluate(() => {
    const t = document.querySelector('.chat-thread').getBoundingClientRect()
    const c = document.querySelector('.chat-composer__inner').getBoundingClientRect()
    return `thread x=${Math.round(t.left)} w=${Math.round(t.width)} composerTop=${Math.round(c.top)}`
  })
  console.log('start', await box())
  for (const name of ['IT', 'Nhân sự', 'Quy chế', 'Chung']) {
    await page.evaluate(() => { window.__shift = 0 })
    await page.getByRole('radio', { name: new RegExp(name) }).click()
    await page.waitForTimeout(700)
    const shift = await page.evaluate(() => Math.round(window.__shift * 1000) / 1000)
    console.log(`empty chat -> ${name}: shift=${shift}`, await box())
  }
  if (OUT) await page.screenshot({ path: path.join(OUT, 'chat_tabs_empty.png') })
  // Started conversation: switching asks first.
  await page.getByRole('radio', { name: /IT/ }).click()
  await page.locator('textarea').first().fill('Cách cài đặt plugin ký số?')
  await page.locator('textarea').first().press('Enter')
  await page.waitForFunction(() => document.querySelectorAll('.chat-answer').length > 0, null, { timeout: 240000 })
  await page.waitForTimeout(1500)
  await page.evaluate(() => { window.__shift = 0 })
  await page.getByRole('radio', { name: /Quy chế/ }).click()
  await page.waitForTimeout(600)
  const dialog = await page.locator('.ant-modal-confirm').isVisible().catch(() => false)
  console.log('started chat -> Quy chế: confirmation shown =', dialog)
  if (OUT) await page.screenshot({ path: path.join(OUT, 'chat_tabs_confirm.png') })
  await page.getByRole('button', { name: 'Chuyển tab' }).click()
  await page.waitForTimeout(900)
  const shift = await page.evaluate(() => Math.round(window.__shift * 1000) / 1000)
  console.log(`after confirm: shift=${shift}`, await box())
  if (OUT) await page.screenshot({ path: path.join(OUT, 'chat_tabs_after.png') })
  await browser.close()
})()
