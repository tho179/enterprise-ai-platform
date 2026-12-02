// Screenshots of the features added after the first capture (chat tabs, review
// queue, suggestions, AI monitoring) for the condensed thesis.
//   node docs/thesis/submission/tools/capture_ui_v2.cjs <out_dir> [base_url]
const path = require('path')
const { chromium } = require(path.resolve(__dirname, '../../../../frontend/node_modules/playwright-core'))

const OUT = process.argv[2]
const BASE = process.argv[3] || 'http://localhost:3000'
const ANSWER_TIMEOUT = 240000

async function login(page, email) {
  await page.goto(`${BASE}/login`)
  await page.waitForTimeout(1500)
  await page.getByPlaceholder('ten.ban@congty.vn').fill(email)
  await page.getByPlaceholder('Nhập mật khẩu').fill(process.env.DEMO_PASSWORD || 'Demo@123')
  await page.locator('button[type="submit"]').click()
  await page.waitForURL((url) => !url.pathname.startsWith('/login'), { timeout: 30000 })
  await page.waitForTimeout(2500)
}

async function ask(page, tab, question, shot, { like = false } = {}) {
  await page.goto(`${BASE}/chat`)
  await page.waitForTimeout(2500)
  await page.getByText('Cuộc trò chuyện mới').first().click()
  await page.waitForTimeout(800)
  if (tab) {
    await page.locator('.chat-scope .ant-segmented-item', { hasText: tab }).first().click()
    await page.waitForTimeout(1000)
  }
  const before = await page.locator('.chat-answer').count()
  const box = page.locator('textarea').first()
  await box.fill(question)
  await box.press('Enter')
  await page.waitForFunction((n) => document.querySelectorAll('.chat-answer').length > n, before,
    { timeout: ANSWER_TIMEOUT })
  await page.waitForTimeout(2500)
  if (like) {
    const button = page.getByLabel('Câu trả lời đúng').last()
    if (await button.count()) {
      await button.click()
      await page.waitForTimeout(1500)
    }
  }
  await page.screenshot({ path: path.join(OUT, shot) })
  console.log('captured', shot)
}

async function shoot(page, url, shot, wait = 3500) {
  await page.goto(`${BASE}${url}`)
  await page.waitForTimeout(wait)
  await page.screenshot({ path: path.join(OUT, shot) })
  console.log('captured', shot)
}

;(async () => {
  const browser = await chromium.launch({ channel: 'msedge', headless: true })
  const context = () => browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1.25 })

  // Employee: a cited answer in a tab, rated 👍 so it reaches the suggestion queue.
  const emp = await (await context()).newPage()
  emp.setDefaultTimeout(60000)
  await login(emp, 'nva@congty.vn')
  await ask(emp, 'Tham khảo', process.env.EXTERNAL_QUESTION
    || 'Luật Bảo vệ quyền lợi người tiêu dùng 2023 áp dụng cho những đối tượng nào?',
    '14_tab_tham_khao.png', { like: process.env.LIKE === '1' })

  const admin = await (await context()).newPage()
  admin.setDefaultTimeout(60000)
  await login(admin, 'admin@congty.vn')
  await ask(admin, 'IT', 'Hướng dẫn cài đặt phần mềm plugin ký số', '13_tab_it.png')
  await shoot(admin, '/documents/reviews', '15_hang_doi_duyet.png')
  await shoot(admin, '/ai/suggestions', '16_hang_doi_goi_y.png')
  await shoot(admin, '/ai/monitoring', '17_giam_sat_ai.png', 5000)
  await admin.goto(`${BASE}/documents`)
  await admin.waitForTimeout(3000)
  const link = admin.locator('.ant-table-row').first()
  if (await link.count()) {
    await link.click()
    await admin.waitForTimeout(3500)
    await admin.screenshot({ path: path.join(OUT, '18_chi_tiet_tai_lieu.png') })
    console.log('captured 18_chi_tiet_tai_lieu.png')
  }
  await browser.close()
})()
