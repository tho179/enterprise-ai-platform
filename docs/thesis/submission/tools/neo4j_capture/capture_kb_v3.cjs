// Neo4j Browser views for Chapter 4 after the KB moved to Cypher (ontology, rules, inference).
// Works with the 2025+ Browser ("Query" UI): every result is a frame; tables are cut from the
// frame, graphs are exported with the frame's own "Download as PNG".
//   NEO4J_PASSWORD=... node docs/thesis/submission/tools/neo4j_capture/capture_kb_v3.cjs <out_dir> [name...]
// Needs playwright-core: see the top of tools/capture_ui.cjs.
// Every query reads only what ai-service/app/knowledge_graph/cypher/*.cypher wrote.
const path = require('path')
const { chromium } = require('playwright-core')

const OUT = process.argv[2]
const ONLY = process.argv.slice(3)
const PASSWORD = process.env.NEO4J_PASSWORD

// caption property per label ("Customize Style" panel)
const CAPTIONS = {
  KnowledgeBase: 'kb_id', Document: 'title', Chunk: 'chunk_index', Entity: 'name', Claim: 'value',
  Concept: 'name', Alias: 'text', EntityType: 'name', Rule: 'id', AgentRule: 'id', SourceType: 'name',
}

const SHOTS = [
  // ---- graphs
  { name: 'neo4j_g10_ban_the', view: 'graph',
    q: "MATCH p=(:Alias)-[:ALIAS_OF]->(c:Concept {type:'chuc_danh'})-[:INSTANCE_OF]->(:EntityType) RETURN p " +
       "UNION MATCH p=(:Entity)-[:REALIZES]->(:Concept {type:'chuc_danh'}) RETURN p" },
  { name: 'neo4j_g7_hop_nhat_thuc_the', view: 'graph',
    q: "MATCH p=(:Entity)-[:SAME_AS|POSSIBLY_SAME_AS]->(:Entity) RETURN p " +
       "UNION MATCH (e:Entity) WHERE EXISTS { (e)-[:SAME_AS|POSSIBLY_SAME_AS]-() } " +
       "MATCH p=(:Document)-[:HAS_CHUNK]->(:Chunk)-[:MENTIONS]->(e) WITH e, collect(p)[0..3] AS ps UNWIND ps AS p RETURN p" },
  { name: 'neo4j_g5_phien_ban', view: 'graph',
    q: "MATCH p=(:Document)-[:DUPLICATE_OF|SIMILAR_TO|NEW_VERSION_OF]->(:Document) RETURN p" },
  { name: 'neo4j_schema_v3', view: 'graph', q: 'CALL db.schema.visualization()', style: false },
  // ---- tables
  { name: 'neo4j_luat_suy_dien', view: 'table',
    q: "MATCH (r:Rule) RETURN r.kind AS loai, r.id AS luat, r.priority AS uu_tien, " +
       "coalesce(r.property, '') AS so_sanh_theo, r.description AS mo_ta ORDER BY loai, uu_tien" },
  { name: 'neo4j_vi_sao_bi_loai', view: 'table',
    q: "MATCH (ld:Document)-[:HAS_CHUNK]->(:Chunk)-[:ASSERTS]->(loser:Claim)-[c:CONFLICTS_WITH]->(winner:Claim) " +
       "MATCH (rule:Rule {id: c.reason}) " +
       "RETURN DISTINCT loser.value AS gia_tri_bi_loai, ld.title AS nguon_bi_loai, ld.effective_date AS hieu_luc, " +
       "winner.value AS gia_tri_duoc_chon, rule.id AS luat ORDER BY coalesce(hieu_luc, '') " },
  { name: 'neo4j_luat_tac_tu', view: 'table',
    q: "MATCH (r:AgentRule) RETURN r.priority AS uu_tien, r.id AS luat, " +
       "[k IN keys(r) WHERE NOT k IN ['id','priority','action','description'] | k + ' = ' + toString(r[k])] AS dieu_kien, " +
       "r.action AS hanh_dong ORDER BY uu_tien" },
  { name: 'neo4j_hop_nhat_mo', view: 'table',
    q: "MATCH (a:Entity)-[r:SAME_AS|POSSIBLY_SAME_AS]->(b:Entity) " +
       "RETURN type(r) AS quan_he, r.score AS do_giong, r.membership AS muc_thuoc, " +
       "a.name AS thuc_the_a, b.name AS thuc_the_b ORDER BY do_giong DESC" },
  { name: 'neo4j_von_dieu_le', view: 'table',
    q: "MATCH (x:Claim {attribute: 'Vốn điều lệ'})<-[:ASSERTS]-(:Chunk)<-[:HAS_CHUNK]-(d:Document) " +
       "OPTIONAL MATCH (x)-[cf:CONFLICTS_WITH]->(:Claim) " +
       "RETURN d.title AS nguon, d.effective_date AS hieu_luc, x.value AS gia_tri, x.status AS trang_thai, " +
       "x.confidence AS do_tin_cay, cf.reason AS luat ORDER BY hieu_luc" },
  // the chunk cited in the answer of Hình 6.4 (Quy chế hoạt động HĐQT, trang 5, Điều 6)
  { name: 'neo4j_doan_trich_dan', view: 'table', width: 1250,
    q: "MATCH (d:Document)-[:HAS_CHUNK]->(c:Chunk {chunk_id: 'doc-1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7-v1-c11'}) " +
       "RETURN d.title AS tai_lieu, c.chunk_id AS ma_doan, c.page_start AS trang, c.section_path AS duong_dan_muc, " +
       "[(c)-[:MENTIONS]->(e:Entity) | e.name] AS thuc_the" },
  { name: 'neo4j_trung_lap_phien_ban', view: 'table', width: 1300,
    q: "MATCH (a:Document)-[r:DUPLICATE_OF|NEW_VERSION_OF]->(b:Document) " +
       "RETURN type(r) AS canh, a.title AS tai_lieu, b.title AS tai_lieu_kia, " +
       "round(r.overlap, 2) AS do_chong_lap, coalesce(a.is_current, true) AND a.duplicate_of IS NULL AS con_dung " +
       "ORDER BY canh, tai_lieu" },
  { name: 'neo4j_ban_the_bang', view: 'table',
    q: "MATCH (c:Concept {gazetteer:false})-[:INSTANCE_OF]->(t:EntityType) " +
       "OPTIONAL MATCH (a:Alias)-[:ALIAS_OF]->(c) WITH c, t, a ORDER BY a.lang DESC, a.ord " +
       "WITH t.name AS lop, c.ord AS thu_tu, c.name AS khai_niem, collect(a.text + ' (' + a.lang + ')') AS ten_goi_khac " +
       "RETURN lop, khai_niem, ten_goi_khac ORDER BY lop, thu_tu LIMIT 14" },
]

async function closeModals(page) {
  for (let i = 0; i < 3; i++) {
    const tip = page.getByText('Dismiss', { exact: true })        // "Work in tabs" tour
    if (await tip.count()) { await tip.first().click({ force: true }).catch(() => {}); await page.waitForTimeout(400) }
    if (!(await page.locator('.ndl-modal-root').count())) return
    await page.keyboard.press('Escape'); await page.waitForTimeout(500)
  }
}

// Let the result frame grow to show every row instead of scrolling inside it.
async function unclip(page) {
  // The result grid sits in a box capped at 500 px (max-h-[500px]); lift the cap
  // to the grid's full height so every row is in the picture.
  await page.evaluate(() => {
    const f = [...document.querySelectorAll('div.rounded-sm.border')].find(d => d.textContent.includes('neo4j$'))
    if (!f) return
    const grid = f.querySelector('.ndl-data-grid-scrollable')
    const full = grid ? grid.scrollHeight + 60 : null
    for (const d of f.querySelectorAll('*')) {
      if (getComputedStyle(d).maxHeight === '500px') d.style.maxHeight = 'none'
    }
    if (full) for (const d of f.querySelectorAll('*')) {
      if (Math.abs(d.getBoundingClientRect().height - 500) < 2) d.style.height = full + 'px'
    }
  })
  await page.waitForTimeout(800)
}

async function run(page, query, wait = 7000) {
  await closeModals(page)
  await page.locator('.cm-content').first().click({ force: true })
  await page.keyboard.press('Control+A')
  await page.keyboard.press('Delete')
  await page.keyboard.insertText(query)
  await page.keyboard.press('Escape')                 // close the autocomplete list
  await page.keyboard.press('Control+Enter')
  await page.waitForTimeout(wait)
}

const frame = (page) => page.locator('div.rounded-sm.border:has-text("neo4j$")').first()

async function styleLabels(page) {
  for (const [label, caption] of Object.entries(CAPTIONS)) {
    const chip = page.getByText(new RegExp(`^${label} \\(\\d+\\)$`)).first()
    if (!(await chip.count())) continue
    await chip.click()
    await page.waitForTimeout(600)
    const btn = page.getByText(caption, { exact: true }).last()
    if (await btn.count()) await btn.click()
    await page.waitForTimeout(300)
    // Size circles are one row under "Size:"; a large one makes captions readable.
    const sizeLabel = page.getByText('Size:', { exact: true }).last()
    const box = await sizeLabel.boundingBox()
    if (box) { await page.mouse.click(box.x + 212, box.y + box.height + 21); await page.waitForTimeout(300) }
    await page.keyboard.press('Escape')
    await page.waitForTimeout(300)
  }
}

;(async () => {
  const browser = await chromium.launch({ channel: 'msedge', headless: true })
  const ctx = await browser.newContext({ viewport: { width: 2000, height: 1700 }, deviceScaleFactor: 2, acceptDownloads: true })
  for (const shot of SHOTS) {
    if (ONLY.length && !ONLY.includes(shot.name)) continue
    // Label styles persist per browser context; the schema view needs the defaults.
    // shot.width: a narrower window for tables, so their text prints larger
    const page = shot.style === false || shot.width
      ? await (await browser.newContext({ viewport: { width: shot.width || 2000, height: 1700 }, deviceScaleFactor: 2, acceptDownloads: true })).newPage()
      : await ctx.newPage()
    await page.goto('http://localhost:7474/browser/', { waitUntil: 'domcontentloaded', timeout: 120000 })
    if (await page.waitForSelector('input[type=password]', { timeout: 15000 }).catch(() => null)) {
      await page.fill('input[type=password]', PASSWORD)
      await page.press('input[type=password]', 'Enter')
    }
    await page.waitForTimeout(5000)
    const collapse = page.getByLabel('Queries').first()   // hide the saved-queries sidebar
    if (await collapse.count()) await collapse.click().catch(() => {})
    await run(page, shot.q)
    if (shot.view === 'table') {
      await closeModals(page)
      await unclip(page)
      await frame(page).screenshot({ path: path.join(OUT, `${shot.name}.png`) })
      console.log('captured', shot.name)
      await page.close()
      continue
    }
    if (shot.style !== false) {
      await styleLabels(page)
      await run(page, shot.q)                            // re-layout with the new node sizes
    }
    await page.evaluate(() => {                           // enlarge the graph canvas
      for (const el of document.querySelectorAll('div')) {
        const r = el.getBoundingClientRect()
        if (Math.abs(r.height - 500) < 3 && r.width > 700) { el.style.height = '1350px'; el.style.maxHeight = 'none' }
      }
      window.dispatchEvent(new Event('resize'))
    })
    await page.waitForTimeout(2500)
    const fit = page.getByLabel('Zoom to fit').first(); if (await fit.count()) { await fit.click(); await page.waitForTimeout(3000) }
    await page.mouse.move(5, 5)
    const dl = page.getByLabel('Download as PNG').first()
    const [download] = await Promise.all([page.waitForEvent('download', { timeout: 20000 }).catch(() => null), dl.click({ force: true })])
    if (download) { await download.saveAs(path.join(OUT, `${shot.name}.png`)); console.log('captured', shot.name) }
    else { await frame(page).screenshot({ path: path.join(OUT, `${shot.name}.png`) }); console.log('frame shot', shot.name) }
    const counts = await page.evaluate(() => document.body.innerText.match(/Nodes \(\d+\)|Relationships \(\d+\)/g))
    console.log('   ', JSON.stringify(counts))
    await page.close()
  }
  await browser.close()
})()
