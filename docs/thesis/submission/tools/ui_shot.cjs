// Screenshot pages with a tall window: node ui_shot.cjs <out_dir> <height> /route ...
const path = require('path')
const { chromium } = require(path.resolve(__dirname, '../../../../frontend/node_modules/playwright-core'))

const [OUT, HEIGHT, ...ROUTES] = process.argv.slice(2)
const BASE = process.env.BASE || 'http://localhost:3000'

;(async () => {
  const browser = await chromium.launch({ channel: 'msedge', headless: true, ignoreDefaultArgs: ['--hide-scrollbars'] })
  const page = await (await browser.newContext({ viewport: { width: 1440, height: Number(HEIGHT) } })).newPage()
  await page.goto(`${BASE}/login`)
  await page.getByPlaceholder('ten.ban@congty.vn').fill(process.env.EMAIL || 'admin@congty.vn')
  await page.getByPlaceholder('Nhập mật khẩu').fill('Demo@123')
  await page.locator('button[type="submit"]').click()
  await page.waitForURL((url) => !url.pathname.startsWith('/login'), { timeout: 30000 })
  for (const route of ROUTES) {
    await page.goto(`${BASE}${route}`)
    await page.waitForTimeout(3500)
    await page.screenshot({ path: path.join(OUT, route.replace(/\//g, '_') + '_tall.png') })
    console.log('shot', route)
  }
  await browser.close()
})()
