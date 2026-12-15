// Screenshots of the current web app for Chapters 2, 5 and 6: every role,
// the chat (one scope), "Quên mật khẩu", the office work of M6 (leave, approvals, IT requests, IT queue)
// choosing a direct manager, and the work of M7 (tasks, hours, the team page, evaluation). Nothing is
// submitted: chat questions and the question to the external AI are the only writes
// (a conversation and a line in the ticket's history, as in normal use).
//   node docs/thesis/submission/tools/capture_ui.cjs <out_dir> [base_url]
// Needs the full stack up (docker compose up -d), the demo accounts, and once:
//   npm install --prefix docs/thesis/submission/tools --no-save --no-package-lock playwright-core
const path = require('path')
const { chromium } = require('playwright-core')

const OUT = process.argv[2]
const BASE = process.argv[3] || 'http://localhost:3000'
const ANSWER_TIMEOUT = 240000
const only = (process.env.CAPTURE_ONLY || '').split(',').filter(Boolean)
const wanted = (shot) => only.length === 0 || only.some((key) => shot.startsWith(key))

async function snap(page, shot) {
  await page.screenshot({ path: path.join(OUT, shot) })
  console.log('captured', shot)
}

async function login(browser, email, shotLogin = false) {
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1.25 })
  const page = await context.newPage()
  page.setDefaultTimeout(60000)
  await page.goto(`${BASE}/login`)
  await page.waitForTimeout(1500)
  if (shotLogin && wanted('01_')) await snap(page, '01_dang_nhap.png')
  if (shotLogin && wanted('35_')) {
    // "Quên mật khẩu": the request form, filled in but not sent
    await page.getByRole('button', { name: 'Quên mật khẩu?' }).click()
    await page.getByLabel('Email cần đặt lại mật khẩu').fill('nva@congty.vn')
    await page.getByPlaceholder('Ví dụ: số máy lẻ hoặc giờ có thể liên hệ').fill('Gọi giúp tôi qua máy lẻ 214')
    await page.waitForTimeout(600)
    await snap(page, '35_quen_mat_khau.png')
    await page.keyboard.press('Escape')
    await page.waitForTimeout(500)
  }
  await page.getByPlaceholder('ten.ban@congty.vn').fill(email)
  await page.getByPlaceholder('Nhập mật khẩu').fill(process.env.DEMO_PASSWORD || 'Demo@123')
  await page.locator('button[type="submit"]').click()
  await page.waitForURL((url) => !url.pathname.startsWith('/login'), { timeout: 30000 })
  await page.waitForTimeout(2500)
  return page
}

async function shoot(page, url, shot, wait = 3000) {
  if (!wanted(shot)) return
  await page.goto(`${BASE}${url}`)
  await page.waitForTimeout(wait)
  await snap(page, shot)
}

// `then` names a shot taken after the answer (the citation viewer): the question is asked
// for it even when `shot` itself is not wanted, and `shot` is then not saved.
async function ask(page, question, shot, { openTrace = true, then = '' } = {}) {
  if (!wanted(shot) && !(then && wanted(then))) return false
  await page.goto(`${BASE}/chat`)
  await page.waitForTimeout(2000)
  await page.getByText('Cuộc trò chuyện mới').first().click()
  await page.waitForTimeout(800)
  const before = await page.locator('.chat-answer').count()
  const box = page.locator('textarea').first()
  await box.fill(question)
  await box.press('Enter')
  await page.waitForFunction((n) => document.querySelectorAll('.chat-answer').length > n, before,
    { timeout: ANSWER_TIMEOUT })
  await page.waitForTimeout(1500)
  if (openTrace) {
    const trace = page.locator('.agent-trace summary').last()
    if (await trace.count()) {
      await trace.click()
      await page.locator('.agent-trace').last().scrollIntoViewIfNeeded()
    }
  }
  await page.waitForTimeout(800)
  if (wanted(shot)) await snap(page, shot)
  return true
}

async function openFirstCitation(page, shot, scrollPdf) {
  const source = page.locator('.chat-source-button').last()
  if (!(await source.count())) return
  await source.click()
  await page.waitForTimeout(1500)
  // Only an uploaded PDF opens in the viewer; KB1 and KB2 sources show their file or link.
  const cards = page.locator('.citation-card')
  const card = scrollPdf ? cards.filter({ hasText: 'Tài liệu tải lên' }).first() : cards.first()
  if (await card.count()) {
    await card.click()
    await page.waitForTimeout(scrollPdf ? 8000 : 2500)
    if (scrollPdf) {
      // The viewer does not always honour the scroll target; scroll by hand.
      await page.mouse.move(1150, 650)
      for (let i = 0; i < 2; i += 1) {
        await page.mouse.wheel(0, 90)
        await page.waitForTimeout(400)
      }
      await page.waitForTimeout(1500)
    }
  }
  await snap(page, shot)
  await page.keyboard.press('Escape')
}

;(async () => {
  const browser = await chromium.launch({ channel: 'msedge', headless: !process.env.HEADED })

  // ---------------------------------------------------------------- administrator
  const admin = await login(browser, 'admin@congty.vn', true)
  await shoot(admin, '/dashboard', '06_tong_quan.png')
  await shoot(admin, '/documents', '02_kho_tai_lieu.png')
  await shoot(admin, `/search?q=${encodeURIComponent('thời gian thử việc')}`, '04_tim_kiem.png', 6000)
  await shoot(admin, '/users', '05_nguoi_dung.png')
  await shoot(admin, '/ai/suggestions', '16_hang_doi_goi_y.png')
  await shoot(admin, '/ai/monitoring', '17_giam_sat_ai.png', 5000)
  if (wanted('18_')) {
    await admin.goto(`${BASE}/documents`)
    await admin.waitForTimeout(3000)
    const row = admin.locator('.ant-table-row').first()
    if (await row.count()) {
      await row.click()
      await admin.waitForTimeout(3500)
      await snap(admin, '18_chi_tiet_tai_lieu.png')
    }
  }
  if (wanted('34_')) {
    // The direct-manager picker of an employee (opened, nothing chosen).
    await admin.goto(`${BASE}/users`)
    await admin.waitForTimeout(3000)
    await admin.getByLabel(/Quản lý tài khoản Lê Hoàng B/).first().click()
    await admin.waitForTimeout(1500)
    const picker = admin.getByLabel(/Quản lý trực tiếp của/).first()
    await picker.scrollIntoViewIfNeeded()
    await picker.click()
    await admin.waitForTimeout(1200)
    await snap(admin, '34_chon_quan_ly.png')
    await admin.keyboard.press('Escape')
  }
  if (await ask(admin, 'Hội đồng Quản trị gồm bao nhiêu thành viên?', '07_hoi_dap_trich_dan.png',
    { then: '08_' })) {
    if (wanted('08_')) await openFirstCitation(admin, '08_xem_nguon_pdf.png', true)
  }
  await ask(admin, 'Vốn điều lệ hiện nay của công ty là bao nhiêu?', '09_tac_tu_von_dieu_le.png')
  await ask(admin, 'Giá vàng hôm nay là bao nhiêu?', '10_tu_choi.png')
  if (await ask(admin, 'Ngày 10/6/2015 công ty đổi tên thành gì?', '11_tra_loi_kb2.png',
    { then: '12_' })) {
    if (wanted('12_')) await openFirstCitation(admin, '12_trich_dan_web.png', false)
  }

  // ------------------------------------------------------------------ manager
  const manager = await login(browser, 'manager@congty.vn')
  await shoot(manager, '/documents/upload', '03_tai_len.png')
  if (wanted('31_')) {
    await manager.goto(`${BASE}/approvals`)
    await manager.waitForTimeout(3000)
    await snap(manager, '31_phe_duyet.png')
  }
  await shoot(manager, '/work/team', '40_cong_viec_doi_ngu.png')
  await shoot(manager, '/team', '44_doi_ngu.png')
  if (wanted('43_')) {
    // the evaluation that the employee has finished: figures beside the form to score
    await manager.goto(`${BASE}/evaluations/team`)
    await manager.waitForTimeout(3000)
    await manager.locator('.ant-table-row', { hasText: 'Nguyễn Văn A' }).first()
      .getByRole('link').first().click()
    await manager.waitForTimeout(2500)
    await snap(manager, '43_danh_gia.png')
  }

  // ----------------------------------------------------------------- employee
  const emp = await login(browser, 'nva@congty.vn')
  await ask(emp, 'Nhân viên phải làm gì khi bị lộ mật khẩu hoặc quyền truy cập?', '13_tab_chung.png')
  await ask(emp, process.env.EXTERNAL_QUESTION
    || 'Luật Bảo vệ quyền lợi người tiêu dùng 2023 áp dụng cho những đối tượng nào?',
  '14_tab_tham_khao.png')
  await shoot(emp, '/work/tasks', '41_viec_cua_toi.png')
  if (wanted('42_')) {
    await emp.goto(`${BASE}/work/time`)
    await emp.waitForTimeout(2500)
    await snap(emp, '42_gio_lam.png')
  }
  if (wanted('30_')) {
    await emp.goto(`${BASE}/leave?tab=new`)
    await emp.waitForTimeout(2500)
    await emp.getByPlaceholder('Ngày bắt đầu').click()
    await emp.waitForTimeout(1000)
    await snap(emp, '30_nghi_phep.png')
    await emp.keyboard.press('Escape')
  }
  if (wanted('32_')) {
    await emp.goto(`${BASE}/tickets?tab=new`)
    await emp.waitForTimeout(2500)
    await emp.getByPlaceholder('Ví dụ: Không kết nối được VPN').fill('Máy in tầng 3 không in được')
    await emp.locator('textarea').first().fill(
      'Từ sáng nay máy in HP tầng 3 báo kẹt giấy dù đã lấy hết giấy ra; cả phòng Nhân sự không in được hợp đồng.')
    await emp.getByRole('button', { name: /Phân tích bằng AI/ }).click()
    await emp.waitForSelector('.ai-suggestion', { timeout: 60000 })
    await emp.waitForTimeout(1000)
    await snap(emp, '32_yeu_cau_it.png')
  }

  // ---------------------------------------------------------------- IT support
  if (wanted('33_') || wanted('36_')) {
    const it = await login(browser, 'it@congty.vn')
    await it.goto(`${BASE}/tickets/queue`)
    await it.waitForTimeout(3000)
    await it.getByText('Không kết nối được VPN khi làm việc tại nhà').first().click()
    await it.waitForTimeout(1500)
    const button = it.getByRole('button', { name: /Lấy gợi ý từ AI/ })
    if (await button.count()) {
      await button.click()
      // the steps replace a loading skeleton when the AI answers
      await it.waitForFunction(() => !document.querySelector('.ant-skeleton'), null,
        { timeout: ANSWER_TIMEOUT })
      await it.waitForTimeout(2500)
    }
    if (wanted('33_')) await snap(it, '33_hang_doi_it.png')
    if (wanted('36_')) {
      // the text that leaves the company is shown, already masked, before it is sent
      await it.getByRole('button', { name: /Hỏi AI bên ngoài/ }).click()
      const send = it.locator('.ant-modal-footer button.ant-btn-primary')
      await send.waitFor()
      await it.waitForTimeout(1200)
      await snap(it, '37_truoc_khi_gui_ai_ngoai.png')
      await send.click()
      const warning = it.getByText('Gợi ý từ AI bên ngoài, chưa kiểm chứng')
      await warning.waitFor({ timeout: ANSWER_TIMEOUT })
      await warning.evaluate((node) => node.scrollIntoView({ block: 'start' }))
      await it.mouse.move(1450, 600)
      await it.mouse.wheel(0, -90)
      await it.waitForTimeout(1200)
      await snap(it, '36_ai_ben_ngoai.png')
    }
  }
  await browser.close()
})()
