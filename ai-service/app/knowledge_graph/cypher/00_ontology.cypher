// =====================================================================
// 00_ontology.cypher - Bản thể (TBox) của cơ sở tri thức EAKWP
//
// Tệp này là NGUỒN DUY NHẤT của tri thức miền. Mã Python không còn từ điển
// hay hằng số nào; nó đọc các node dưới đây từ Neo4j (ontology.py).
//
//   (:EntityType {name, label, local})                    lớp thực thể
//   (:Concept {name, type, ord, excluded_after})          thực thể chuẩn
//       -[:INSTANCE_OF]->(:EntityType)
//   (:Alias {text, lang, kind, ord})-[:ALIAS_OF]->(:Concept)
//       lang: vi | en;  kind: full | abbrev (viết tắt: chỉ khớp đúng dấu)
//   (:Concept {gazetteer: true, type: 'van_ban'})          danh mục luật
//   (:Attribute {name, phrase, kind, single_valued, keywords})
//       -[:DESCRIBES]->(:Concept)                          thuộc tính đơn trị
//   (:SourceType {name, trust})                            độ tin cậy nguồn
//   (:ExtractionMethod {name, confidence})                 độ tin cậy trích xuất
//   (:Lexicon {name, words})                               danh sách từ
//   (:Entity)-[:REALIZES]->(:Concept)                      thể hiện trong tài liệu
//
// Nạp bằng:  cypher-shell -f 00_ontology.cypher   (hoặc store.init_schema())
// Mỗi khối "// :name X" là một câu lệnh. Khối ONTOLOGY_RESET xóa bản thể cũ
// để tệp luôn khớp với cơ sở tri thức: sửa tri thức = sửa tệp này rồi nạp lại.
// =====================================================================

// :name ONTOLOGY_RESET
MATCH (n)
WHERE n:EntityType OR n:Concept OR n:Alias OR n:Attribute
   OR n:SourceType OR n:ExtractionMethod OR n:Lexicon
DETACH DELETE n;

// ---------------------------------------------------------------------
// Lớp thực thể. local = true: thực thể đánh số (Điều 5, 1/7/2025) lặp lại ở
// mọi tài liệu nên không được dùng làm cầu nối giữa các tài liệu.
// :name ONTOLOGY_ENTITY_TYPES
UNWIND [
  {name: 'chuc_danh', label: 'Chức danh, cơ quan', local: false},
  {name: 'chu_de', label: 'Chủ đề nghiệp vụ', local: false},
  {name: 'van_ban', label: 'Văn bản pháp luật', local: false},
  {name: 'tieu_de', label: 'Tiêu đề mục', local: false},
  {name: 'dieu_khoan', label: 'Điều khoản', local: true},
  {name: 'moc_thoi_gian', label: 'Mốc thời gian', local: true}
] AS row
MERGE (t:EntityType {name: row.name})
SET t.label = row.label, t.local = row.local;

// ---------------------------------------------------------------------
// Thực thể chuẩn và tên gọi khác (tiếng Việt, viết tắt, tiếng Anh).
// Tài liệu tiếng Anh và tiếng Việt cùng trỏ về một Concept, nên một trang web
// tiếng Anh và một PDF tiếng Việt dùng chung một node.
// excluded_after: bỏ qua khi tên đứng sau cụm này ("Công ty Cổ phần" là loại
// hình doanh nghiệp, không phải chủ đề "Cổ phần").
// :name ONTOLOGY_CONCEPTS
WITH [
  {name: 'Chủ tịch Hội đồng Quản trị', type: 'chuc_danh', vi: ['Chủ tịch Hội đồng Quản trị', 'Chủ tịch HĐQT'], abbr: [], en: ['Chairman of the Board of Directors', 'Chairman of the Board'], excluded_after: []},
  {name: 'Hội đồng Quản trị', type: 'chuc_danh', vi: ['Hội đồng Quản trị'], abbr: ['HĐQT'], en: ['Board of Directors'], excluded_after: []},
  {name: 'Tổng Giám đốc', type: 'chuc_danh', vi: ['Tổng Giám đốc', 'Tổng giám đốc'], abbr: ['TGĐ'], en: ['General Director', 'Chief Executive Officer', 'CEO'], excluded_after: []},
  {name: 'Ban Kiểm soát', type: 'chuc_danh', vi: ['Ban Kiểm soát', 'Ban kiểm soát'], abbr: ['BKS'], en: ['Supervisory Board', 'Board of Supervisors'], excluded_after: []},
  {name: 'Đại hội đồng cổ đông', type: 'chuc_danh', vi: ['Đại hội đồng cổ đông'], abbr: ['ĐHĐCĐ'], en: ['General Meeting of Shareholders', 'General Shareholders Meeting'], excluded_after: []},
  {name: 'Ủy ban Kiểm toán', type: 'chuc_danh', vi: ['Ủy ban Kiểm toán', 'Ủy ban kiểm toán'], abbr: [], en: ['Audit Committee'], excluded_after: []},
  {name: 'Người đại diện theo pháp luật', type: 'chuc_danh', vi: ['Người đại diện theo pháp luật'], abbr: [], en: ['Legal representative'], excluded_after: []},
  {name: 'Kế toán trưởng', type: 'chuc_danh', vi: ['Kế toán trưởng'], abbr: [], en: ['Chief Accountant'], excluded_after: []},
  {name: 'Kiểm soát viên', type: 'chuc_danh', vi: ['Kiểm soát viên'], abbr: [], en: [], excluded_after: []},
  {name: 'Công đoàn', type: 'chuc_danh', vi: ['Công đoàn'], abbr: [], en: [], excluded_after: []},
  {name: 'Người sử dụng lao động', type: 'chuc_danh', vi: ['Người sử dụng lao động'], abbr: ['NSDLĐ'], en: ['Employer'], excluded_after: []},
  {name: 'Người lao động', type: 'chuc_danh', vi: ['Người lao động'], abbr: ['NLĐ'], en: ['Employee', 'Employees'], excluded_after: []},
  {name: 'Cổ tức', type: 'chu_de', vi: ['cổ tức'], abbr: [], en: ['dividend', 'dividends'], excluded_after: []},
  {name: 'Cổ phần', type: 'chu_de', vi: ['cổ phần', 'cổ phiếu'], abbr: [], en: ['shares', 'share capital'], excluded_after: ['cong ty']},
  {name: 'Vốn điều lệ', type: 'chu_de', vi: ['vốn điều lệ'], abbr: [], en: ['charter capital'], excluded_after: []},
  {name: 'Trái phiếu', type: 'chu_de', vi: ['trái phiếu'], abbr: [], en: ['bond', 'bonds'], excluded_after: []},
  {name: 'Hợp đồng lao động', type: 'chu_de', vi: ['hợp đồng lao động'], abbr: [], en: ['labor contract', 'labour contract', 'employment contract'], excluded_after: []},
  {name: 'Tiền lương', type: 'chu_de', vi: ['tiền lương', 'mức lương'], abbr: [], en: ['salary', 'wage', 'wages'], excluded_after: []},
  {name: 'Bảo hiểm xã hội', type: 'chu_de', vi: ['bảo hiểm xã hội'], abbr: ['BHXH'], en: ['social insurance'], excluded_after: []},
  {name: 'Nghỉ hằng năm', type: 'chu_de', vi: ['nghỉ hằng năm', 'nghỉ phép'], abbr: [], en: ['annual leave'], excluded_after: []},
  {name: 'An toàn thông tin', type: 'chu_de', vi: ['an toàn thông tin', 'bảo mật thông tin'], abbr: [], en: ['information security'], excluded_after: []},
  {name: 'Dữ liệu cá nhân', type: 'chu_de', vi: ['dữ liệu cá nhân'], abbr: [], en: ['personal data'], excluded_after: []},
  {name: 'Quyền truy cập', type: 'chu_de', vi: ['quyền truy cập'], abbr: [], en: ['access right', 'access rights', 'access control'], excluded_after: []},
  {name: 'Sự cố', type: 'chu_de', vi: ['sự cố'], abbr: [], en: ['incident', 'incidents'], excluded_after: []},
  {name: 'Đào tạo', type: 'chu_de', vi: ['đào tạo'], abbr: [], en: ['training'], excluded_after: []},
  {name: 'Kỷ luật', type: 'chu_de', vi: ['kỷ luật'], abbr: [], en: ['discipline', 'disciplinary'], excluded_after: []},
  // Tài liệu IT, marketing, hướng dẫn làm việc (ADR 0006): hỏi bằng tiếng Việt,
  // viết tắt hay tiếng Anh đều về cùng một chủ đề.
  {name: 'Mạng riêng ảo', type: 'chu_de', vi: ['mạng riêng ảo', 'kết nối VPN'], abbr: ['VPN'], en: ['virtual private network'], excluded_after: []},
  {name: 'Xác thực đa yếu tố', type: 'chu_de', vi: ['xác thực đa yếu tố', 'xác thực hai yếu tố', 'xác thực 2 lớp'], abbr: ['MFA', '2FA'], en: ['multi-factor authentication', 'two-factor authentication'], excluded_after: []},
  {name: 'Đăng nhập một lần', type: 'chu_de', vi: ['đăng nhập một lần'], abbr: ['SSO'], en: ['single sign-on'], excluded_after: []},
  {name: 'Mật khẩu', type: 'chu_de', vi: ['mật khẩu'], abbr: [], en: ['password', 'passwords', 'passphrase'], excluded_after: []},
  {name: 'Thư điện tử', type: 'chu_de', vi: ['thư điện tử', 'hộp thư'], abbr: [], en: ['email', 'e-mail', 'mailbox'], excluded_after: []},
  {name: 'Thiết bị làm việc', type: 'chu_de', vi: ['máy tính xách tay', 'thiết bị làm việc'], abbr: [], en: ['laptop', 'workstation'], excluded_after: []},
  {name: 'Hỗ trợ kỹ thuật', type: 'chu_de', vi: ['hỗ trợ kỹ thuật', 'bộ phận hỗ trợ CNTT'], abbr: [], en: ['helpdesk', 'help desk', 'service desk', 'IT support'], excluded_after: []},
  {name: 'Sao lưu dữ liệu', type: 'chu_de', vi: ['sao lưu dữ liệu', 'sao lưu'], abbr: [], en: ['backup', 'backups'], excluded_after: []},
  {name: 'Mã độc', type: 'chu_de', vi: ['mã độc', 'mã độc tống tiền'], abbr: [], en: ['malware', 'ransomware'], excluded_after: []},
  {name: 'Lừa đảo trực tuyến', type: 'chu_de', vi: ['lừa đảo qua email', 'thư lừa đảo', 'giả mạo email'], abbr: [], en: ['phishing'], excluded_after: []},
  {name: 'Hội nhập nhân viên mới', type: 'chu_de', vi: ['hội nhập nhân viên mới', 'nhân viên mới'], abbr: [], en: ['onboarding'], excluded_after: []},
  {name: 'Thương hiệu', type: 'chu_de', vi: ['thương hiệu', 'nhận diện thương hiệu'], abbr: [], en: ['brand', 'brand guidelines'], excluded_after: []},
  {name: 'Chiến dịch tiếp thị', type: 'chu_de', vi: ['chiến dịch marketing', 'chiến dịch quảng cáo', 'chiến dịch tiếp thị'], abbr: [], en: ['marketing campaign', 'campaign'], excluded_after: []},
  {name: 'Mạng xã hội', type: 'chu_de', vi: ['mạng xã hội'], abbr: [], en: ['social media'], excluded_after: []},
  {name: 'Khách hàng tiềm năng', type: 'chu_de', vi: ['khách hàng tiềm năng'], abbr: [], en: ['sales lead', 'leads'], excluded_after: []}
] AS rows
UNWIND range(0, size(rows) - 1) AS ord
WITH rows[ord] AS row, ord
MATCH (t:EntityType {name: row.type})
MERGE (c:Concept {name: row.name})
SET c.type = row.type, c.ord = ord, c.excluded_after = row.excluded_after, c.gazetteer = false
MERGE (c)-[:INSTANCE_OF]->(t)
FOREACH (i IN range(0, size(row.vi) - 1) |
  MERGE (a:Alias {text: row.vi[i], lang: 'vi'})
  SET a.ord = i, a.kind = 'full'
  MERGE (a)-[:ALIAS_OF]->(c))
// Viết tắt (HĐQT, BKS) chỉ khớp đúng dấu, độ tin cậy thấp hơn.
FOREACH (i IN range(0, size(row.abbr) - 1) |
  MERGE (a:Alias {text: row.abbr[i], lang: 'vi'})
  SET a.ord = 100 + i, a.kind = 'abbrev'
  MERGE (a)-[:ALIAS_OF]->(c))
FOREACH (i IN range(0, size(row.en) - 1) |
  MERGE (a:Alias {text: row.en[i], lang: 'en'})
  SET a.ord = i, a.kind = 'full'
  MERGE (a)-[:ALIAS_OF]->(c));

// ---------------------------------------------------------------------
// Danh mục tên luật nhiều từ mà luật "Luật + 2 từ" sẽ cắt cụt. Khớp không dấu,
// dấu phẩy có thể mất sau OCR.
// :name ONTOLOGY_LAW_GAZETTEER
UNWIND [
  'Luật Quản lý, sử dụng vốn nhà nước đầu tư vào sản xuất, kinh doanh tại doanh nghiệp',
  'Luật An toàn thông tin mạng',
  'Luật An ninh mạng',
  'Luật Bảo vệ dữ liệu cá nhân',
  'Luật Bảo hiểm xã hội',
  'Luật Chứng khoán',
  'Luật Doanh nghiệp',
  'Bộ luật Lao động',
  'Bộ luật Dân sự'
] AS row
MATCH (t:EntityType {name: 'van_ban'})
MERGE (c:Concept {name: row})
SET c.type = 'van_ban', c.gazetteer = true, c.excluded_after = []
MERGE (c)-[:INSTANCE_OF]->(t);

// ---------------------------------------------------------------------
// Thuộc tính chỉ có một giá trị tại một thời điểm. Hai nguồn nêu hai giá trị
// khác nhau là mâu thuẫn, được giải quyết bằng luật ở 08_rules.cypher.
// phrase: cụm kích hoạt; keywords: lọc nhanh chunk có thể chứa dữ kiện
// (gồm dạng không dấu vì OCR hay mất dấu); check: phép kiểm tra chéo, ở đây
// vốn điều lệ phải bằng số cổ phần x mệnh giá nêu trong cùng đoạn.
// :name ONTOLOGY_ATTRIBUTES
UNWIND [
  {name: 'Vốn điều lệ', ord: 0, phrase: 'vốn điều lệ', kind: 'money', concept: 'Vốn điều lệ',
   keywords: ['vốn điều lệ', 'điều lệ', 'dieu le'], check: 'so_co_phan_x_menh_gia'},
  {name: 'Mệnh giá cổ phần', ord: 1, phrase: 'mệnh giá', kind: 'money_small', concept: 'Cổ phần',
   keywords: ['mệnh giá', 'menh gia'], check: null}
] AS row
MERGE (a:Attribute {name: row.name})
SET a.ord = row.ord, a.phrase = row.phrase, a.kind = row.kind, a.single_valued = true,
    a.keywords = row.keywords, a.check = row.check, a.unit = 'VND'
WITH a, row
MATCH (c:Concept {name: row.concept})
MERGE (a)-[:DESCRIBES]->(c);

// ---------------------------------------------------------------------
// Độ tin cậy của nguồn khi hai nguồn mâu thuẫn. Tài liệu nội bộ (PDF, tệp
// tải lên) là bản chính thức; trang web công khai là bản tóm tắt, có thể cũ.
// :name ONTOLOGY_SOURCE_TYPES
// default_roles: vai trò được đọc tài liệu khi nguồn không tự khai báo.
// KB1/KB2 là tài liệu công bố công khai nên mọi vai trò ('*') đều đọc được;
// tài liệu upload mang allowed_roles do backend đặt (null = không có mặc định);
// nguồn không rõ chỉ ADMIN thấy (danh sách rỗng, ADMIN không bị lọc vai trò).
// citation: cách giao diện mở trích dẫn (pdf_viewer | link | file_path).
UNWIND [
  {name: 'pdf', trust: 1.0, label: 'PDF nghiệp vụ (KB1)', default_roles: ['*'], citation: 'file_path'},
  {name: 'upload', trust: 1.0, label: 'Tài liệu người dùng tải lên', default_roles: null, citation: 'pdf_viewer'},
  {name: 'web', trust: 0.6, label: 'Trang web công khai (KB2)', default_roles: ['*'], citation: 'link'},
  {name: 'unknown', trust: 0.5, label: 'Không rõ nguồn', default_roles: [], citation: 'file_path'}
] AS row
MERGE (s:SourceType {name: row.name})
SET s.trust = row.trust, s.label = row.label,
    s.default_roles = row.default_roles, s.citation = row.citation;

// ---------------------------------------------------------------------
// Độ tin cậy của từng phương pháp trích xuất, ghi lên cạnh MENTIONS. Số điều
// khoản là chắc chắn; viết tắt hoặc khớp bỏ dấu thì không ("công đoạn" bỏ dấu
// trùng "công đoàn").
// :name ONTOLOGY_EXTRACTION_METHODS
UNWIND [
  {name: 'regex_article', confidence: 0.95},
  {name: 'regex_date', confidence: 0.95},
  {name: 'regex_decree', confidence: 0.95},
  {name: 'alias_full', confidence: 0.9},
  {name: 'gazetteer_law', confidence: 0.9},
  {name: 'alias_en', confidence: 0.85},
  {name: 'alias_abbrev', confidence: 0.75},
  {name: 'regex_law', confidence: 0.7},
  {name: 'alias_folded', confidence: 0.6},
  {name: 'heading', confidence: 0.6},
  {name: 'claim_exact', confidence: 0.9},
  {name: 'claim_folded', confidence: 0.6}
] AS row
MERGE (m:ExtractionMethod {name: row.name})
SET m.confidence = row.confidence;

// ---------------------------------------------------------------------
// Danh sách từ dùng trong suy diễn.
// resolution_stopwords: bỏ khi so khớp tên thực thể (09_inference.cypher)
// polarity: từ phủ định / thể; hai tên chỉ khác nhau ở các từ này có nghĩa ngược
// law_stopwords: từ không thể là tên luật ("Luật này", "Luật số ...")
// :name ONTOLOGY_LEXICONS
UNWIND [
  {name: 'resolution_stopwords', words: ['va', 'cua', 'cac', 've', 'doi', 'voi', 'trong', 'the', 'and', 'of']},
  {name: 'polarity', words: ['chua', 'khong', 'da', 'not', 'non', 'no', 'un']},
  {name: 'law_stopwords', words: ['và', 'số', 'này', 'của', 'có', 'về', 'hoặc', 'theo', 'định', 'pháp']}
] AS row
MERGE (l:Lexicon {name: row.name})
SET l.words = row.words;

// ---------------------------------------------------------------------
// Nối thực thể trích từ tài liệu (ABox) với khái niệm của bản thể (TBox).
// :name ONTOLOGY_LINK_ENTITIES
MATCH (e:Entity)
MATCH (c:Concept {name: e.name, type: e.type})
MERGE (e)-[:REALIZES]->(c)
RETURN count(e) AS linked;

// Dữ kiện (Claim) nối với thuộc tính mà nó khẳng định giá trị.
// :name ONTOLOGY_LINK_CLAIMS
MATCH (x:Claim)
MATCH (a:Attribute {name: x.attribute})
MERGE (x)-[:OF_ATTRIBUTE]->(a)
RETURN count(x) AS linked;
