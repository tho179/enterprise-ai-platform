// Screenshot every page of every role at a desktop size, to review the whole UI.
//   node ui_tour.cjs <out_dir> [width] [height]
const fs = require('fs')
const path = require('path')
const { chromium } = require(path.resolve(__dirname, '../../../../frontend/node_modules/playwright-core'))
const BASE = process.env.BASE || 'http://localhost:3000'
const OUT = process.argv[2] || 'tour'
const W = Number(process.argv[3] || 1903)
const H = Number(process.argv[4] || 1040)
const ROLES = (process.env.ROLES || 'admin,manager,nva,it').split(',')

;(async () => {
  fs.mkdirSync(OUT, { recursive: true })
  const browser = await chromium.launch({ channel: 'msedge', headless: true, ignoreDefaultArgs: ['--hide-scrollbars'] })
  // the login page once
  {
    const page = await (await browser.newContext({ viewport: { width: W, height: H } })).newPage()
    await page.goto(`${BASE}/login`); await page.waitForTimeout(1200)
    await page.screenshot({ path: path.join(OUT, '00_login.png') })
  }
  for (const who of ROLES) {
    const page = await (await browser.newContext({ viewport: { width: W, height: H } })).newPage()
    await page.goto(`${BASE}/login`)
    await page.getByPlaceholder('ten.ban@congty.vn').fill(`${who}@congty.vn`)
    await page.getByPlaceholder('Nhập mật khẩu').fill('Demo@123')
    await page.locator('button[type="submit"]').click()
    await page.waitForURL((u) => !u.pathname.startsWith('/login'))
    await page.waitForTimeout(1000)
    const routes = await page.evaluate(() => [...document.querySelectorAll('.app-sidebar__nav a[href]')].map((a) => a.getAttribute('href')))
    routes.push('/profile')
    if (who === 'admin') routes.push('__detail__')
    for (const route of routes) {
      let target = route
      if (route === '__detail__') {
        await page.goto(`${BASE}/documents`); await page.waitForTimeout(1500)
        await page.locator('.ant-table-row').first().click(); await page.waitForTimeout(1500)
        target = new URL(page.url()).pathname
      }
      await page.goto(`${BASE}${target}`)
      await page.waitForTimeout(2600)
      const name = `${who}_${target.replace(/\//g, '_').replace(/^_/, '').slice(0, 40) || 'root'}`
      await page.screenshot({ path: path.join(OUT, `${name}.png`) })
      // the rest of a long page
      const more = await page.evaluate(() => {
        const c = document.querySelector('.app-content')
        return c ? c.scrollHeight - c.clientHeight : 0
      })
      if (more > 200) {
        await page.evaluate(() => { const c = document.querySelector('.app-content'); c.scrollTo(0, c.scrollHeight) })
        await page.waitForTimeout(500)
        await page.screenshot({ path: path.join(OUT, `${name}__bottom.png`) })
      }
      console.log(name, more > 200 ? '(+bottom)' : '')
    }
  }
  await browser.close()
})()
