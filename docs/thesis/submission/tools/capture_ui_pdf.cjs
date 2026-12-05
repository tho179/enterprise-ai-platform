// Hình 6.5 (assets/ui/08_xem_nguon_pdf.png): citation 1 of "Hội đồng Quản trị gồm bao nhiêu thành viên?"
// opened in the PDF viewer, with the highlighted lines in view.
// Edge's PDF viewer (headed or headless) lays the page out for the window width instead of the
// 895 px iframe, so the page is pushed right and cut off; Chrome's viewer fits it. Headless Chrome
// has no PDF viewer, so this runs headed: a browser window shows for about a minute.
//   node docs/thesis/submission/tools/capture_ui_pdf.cjs <out_dir> [base_url]
// Asks the question once (stored as a conversation, as in normal use); nothing else is written.
const path = require('path')
const { chromium } = require(path.resolve(__dirname, '../../../../frontend/node_modules/playwright-core'))

const OUT = process.argv[2]
const BASE = process.argv[3] || 'http://localhost:3000'

;(async () => {
  const browser = await chromium.launch({ channel: 'chrome', headless: false })
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1.25 })
  const page = await context.newPage()
  page.setDefaultTimeout(60000)
  await page.goto(`${BASE}/login`)
  await page.getByPlaceholder('ten.ban@congty.vn').fill('admin@congty.vn')
  await page.getByPlaceholder('Nhập mật khẩu').fill(process.env.DEMO_PASSWORD || 'Demo@123')
  await page.locator('button[type="submit"]').click()
  await page.waitForURL((url) => !url.pathname.startsWith('/login'))
  await page.goto(`${BASE}/chat`)
  await page.waitForTimeout(2000)
  await page.getByText('Cuộc trò chuyện mới').first().click()
  await page.waitForTimeout(800)
  const box = page.locator('textarea').first()
  await box.fill('Hội đồng Quản trị gồm bao nhiêu thành viên?')
  await box.press('Enter')
  await page.waitForFunction(() => document.querySelectorAll('.chat-answer').length > 0, null, { timeout: 240000 })
  await page.waitForTimeout(1500)
  const sources = page.locator('.chat-source-button').last()
  if (await sources.count()) { await sources.click(); await page.waitForTimeout(1500) }
  await page.locator('.citation-card').first().click()
  await page.waitForTimeout(10000)                // the highlighted PDF is built on request
  await page.mouse.click(296, 200)                // hide the viewer's thumbnail sidebar
  await page.waitForTimeout(2500)
  await page.mouse.move(900, 550)
  for (let i = 0; i < 3; i += 1) {                // the named destination puts the passage at the top;
    await page.mouse.wheel(0, -50)                // scroll up to show the article before it
    await page.waitForTimeout(1000)
  }
  await page.screenshot({ path: path.join(OUT, '08_xem_nguon_pdf.png') })
  console.log('captured 08_xem_nguon_pdf.png')
  await browser.close()
})()
