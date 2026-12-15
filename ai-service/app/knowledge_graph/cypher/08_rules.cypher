// =====================================================================
// 08_rules.cypher - Luật của cơ sở tri thức, lưu dưới dạng node
//
//   (:Rule {id, kind, priority, ...})     luật suy diễn trên KB
//       kind = conflict            giải quyết mâu thuẫn dữ kiện (R1-R5)
//              entity_resolution   hợp nhất thực thể mờ
//              duplicate           phát hiện tài liệu trùng
//              series              chuỗi phiên bản văn bản
//              claim_confidence    độ tin cậy của dữ kiện
//   (:AgentRule {id, priority, action, <điều kiện>})   luật sinh của tác tử
//
// Các truy vấn ở 09_inference.cypher đọc các node này; đổi ngưỡng hay thứ tự
// ưu tiên là sửa dữ liệu ở đây, không sửa mã.
// =====================================================================

// :name RULES_RESET
MATCH (n)
WHERE n:Rule OR n:AgentRule
DETACH DELETE n;

// ---------------------------------------------------------------------
// Luật giải quyết mâu thuẫn, xếp theo priority. Các dữ kiện cùng thuộc tính
// được so sánh theo thứ tự từ điển trên khóa [x[R1.property], x[R2.property],
// ...]; dữ kiện đứng đầu thắng. Lý do thua là luật decisive đầu tiên mà bên
// thắng hơn hẳn bên thua; không có luật nào như vậy thì "chưa phân định".
// :name RULES_CONFLICT
UNWIND [
  {id: 'R1_ban_hien_hanh', priority: 1, property: 'is_current', decisive: true,
   description: 'Văn bản hiện hành thắng văn bản đã bị thay thế'},
  {id: 'R2_hieu_luc_moi_hon', priority: 2, property: 'effective_date', decisive: true,
   description: 'Ngày hiệu lực mới hơn thắng'},
  {id: 'R3_nguon_tin_cay_hon', priority: 3, property: 'source_trust', decisive: true,
   description: 'Nguồn chính thức (PDF, tệp tải lên) thắng trang web tóm tắt'},
  {id: 'R4_gia_tri_hop_ly_hon', priority: 4, property: 'plausible', decisive: true,
   description: 'Giá trị khớp số cổ phần x mệnh giá thắng giá trị lệch'},
  {id: 'R5_do_tin_cay_trich_xuat', priority: 5, property: 'confidence', decisive: false,
   description: 'Độ tin cậy trích xuất cao hơn được xếp trước (không đủ để loại bên kia)'}
] AS row
MERGE (r:Rule {id: row.id})
SET r += row, r.kind = 'conflict';

// ---------------------------------------------------------------------
// Hợp nhất thực thể mờ. s = max(trung bình(Dice, Levenshtein), Jaccard từ)
// trên tên đã bỏ dấu; hàm thuộc mờ:
//   μ(s) = 0 nếu s <= low;  (s - low)/(high - low) nếu low < s < high;  1 nếu s >= high
//   μ = 1 -> SAME_AS,  0 < μ < 1 -> POSSIBLY_SAME_AS (chờ người duyệt)
// Hai chốt chặn: khác số (Nghị định 155 / 156) thì s = 0; khác nhau ở từ phủ
// định (Lexicon polarity) thì không bao giờ SAME_AS.
// :name RULES_ENTITY_RESOLUTION
MERGE (r:Rule {id: 'ER_hop_nhat_mo'})
SET r.kind = 'entity_resolution', r.priority = 1,
    r.low = 0.76, r.high = 0.90,
    r.types = ['tieu_de', 'chu_de', 'chuc_danh', 'van_ban'],
    r.description = 'Hai tên cùng loại, giống nhau đủ mức thì là một thực thể';

// ---------------------------------------------------------------------
// Tài liệu trùng. overlap = tỉ lệ shingle 5 từ chung trên tập nhỏ hơn.
// overlap >= duplicate: DUPLICATE_OF (ẩn bản trùng khỏi truy xuất)
// similar <= overlap < duplicate: SIMILAR_TO (thường là phiên bản / phụ lục)
// min_length_ratio: bản ngắn hơn phải dài ít nhất ngần này so với bản kia; một trích
// đoạn nằm trọn trong văn bản dài không phải bản trùng của nó.
// Bản giữ lại: ưu tiên upload, rồi hiện hành, tin cậy hơn, dài hơn.
// :name RULES_DUPLICATE
MERGE (r:Rule {id: 'DUP_trung_lap'})
SET r.kind = 'duplicate', r.priority = 1, r.duplicate = 0.95, r.similar = 0.8, r.min_length_ratio = 0.6,
    r.description = 'Hai tài liệu gần như cùng nội dung: giữ một bản';

// :name RULES_SERIES
MERGE (r:Rule {id: 'VS_chuoi_phien_ban'})
SET r.kind = 'series', r.priority = 1, r.source_types = ['pdf', 'web', 'upload'],
    r.renamed_overlap = 0.9,
    r.description = 'Các văn bản cùng tên, khác năm là các phiên bản; bản mới nhất là hiện hành';

// Văn bản sửa đổi một phần (bản điều chỉnh, phụ lục sửa đổi). Python chỉ đọc
// chỉ thị "Sửa đổi, bổ sung khoản N Điều M như sau", "Bãi bỏ Điều M" và văn bản
// gốc được nêu tên ở phần mở đầu (amendments.py); hai luật dưới đây quyết định.
//   AM1: bản sửa đổi mới hơn bản gốc đang hiện hành -> đoạn của Điều bị sửa
//        (replacing_actions, không nêu khoản) bị thay; sửa từng khoản thì giữ
//        đoạn gốc và gắn ghi chú; bản sửa đổi sau thay bản sửa đổi trước.
//   AM2: đã có một bản mới hơn của văn bản gốc -> bản sửa đổi đã được hợp nhất
//        vào bản đó và không còn là căn cứ.
// :name RULES_AMENDMENT
UNWIND [
  {id: 'AM1_sua_doi_tung_dieu', priority: 1, replacing_actions: ['sua_doi', 'bai_bo'],
   description: 'Bản sửa đổi mới hơn thay nội dung Điều, khoản mà nó sửa trong văn bản gốc'},
  {id: 'AM2_da_hop_nhat', priority: 2,
   description: 'Bản sửa đổi cũ hơn một bản mới của văn bản gốc đã được hợp nhất vào bản đó'}
] AS row
MERGE (r:Rule {id: row.id})
SET r += row, r.kind = 'amendment';

// Độ tin cậy dữ kiện = độ tin cậy phương pháp (claim_exact / claim_folded)
//                      x độ tin cậy nguồn x (implausible_factor nếu giá trị lệch)
// :name RULES_CLAIM_CONFIDENCE
MERGE (r:Rule {id: 'CF_do_tin_cay_du_kien'})
SET r.kind = 'claim_confidence', r.priority = 1, r.implausible_factor = 0.5,
    r.description = 'Dữ kiện lệch số cổ phần x mệnh giá bị giảm một nửa độ tin cậy';

// ---------------------------------------------------------------------
// Luật sinh của tác tử: IF <điều kiện> THEN <hành động>. Luật có priority nhỏ
// nhất mà mọi điều kiện đều đúng sẽ được kích hoạt (SELECT_AGENT_RULE).
// Điều kiện là thuộc tính của node; thuộc tính vắng mặt = không xét.
//   max_content_words  số từ có nghĩa của câu hỏi <= giá trị này
//   needs_attribute / needs_article / needs_entity   câu hỏi có / không có
//   needs_graph        đồ thị đang sẵn sàng
//   flag               cờ cấu hình phải bật
//   last_action, last_action_prefix, last_answered   kết quả bước trước
//   last_internal      câu trả lời trước dựa trên tài liệu nội bộ (true | false)
//   attribute_found    'unknown' | 'true' | 'false'
//   not_tried          công cụ này chưa được thử
//   nothing_tried      chưa thử công cụ truy xuất nào
// Hành động: refuse | respond | kb_attribute | retrieve:flat_rag | retrieve:hybrid_rag
// :name RULES_AGENT
UNWIND [
  {id: 'R1_cau_hoi_rong', priority: 1, action: 'refuse',
   description: 'Câu hỏi quá ngắn để tìm kiếm (dưới 2 từ có nghĩa)',
   max_content_words: 1},
  {id: 'R2_tra_loi_xong', priority: 2, action: 'respond',
   description: 'Lần truy xuất trước đã có câu trả lời từ tài liệu nội bộ, qua cổng bằng chứng',
   last_action_prefix: 'retrieve:', last_answered: true, last_internal: true},
  {id: 'R3_thuoc_tinh_mot_gia_tri', priority: 3, action: 'kb_attribute',
   description: 'Hỏi giá trị của thuộc tính chỉ có một giá trị (vốn điều lệ, mệnh giá): đọc giá trị đã giải quyết mâu thuẫn trong KB',
   needs_attribute: true, needs_graph: true, attribute_found: 'unknown'},
  {id: 'R4_thuoc_tinh_da_co', priority: 4, action: 'respond',
   description: 'KB đã có giá trị được chấp nhận cho thuộc tính',
   last_action: 'kb_attribute', attribute_found: 'true'},
  {id: 'R5_tim_moi_tai_lieu', priority: 5, action: 'retrieve:hybrid_rag',
   description: 'Tìm trong mọi tài liệu hiện hành: vector của tài liệu tải lên kết hợp đồ thị của toàn bộ KB',
   needs_graph: true, not_tried: 'hybrid_rag'},
  {id: 'R6_doi_chieu_vector', priority: 6, action: 'retrieve:flat_rag',
   description: 'Bị cổng bằng chứng từ chối, chỉ có tài liệu bên ngoài, hoặc không có đồ thị: tìm lại chỉ bằng vector',
   not_tried: 'flat_rag'},
  {id: 'R7_chi_co_tham_khao', priority: 7, action: 'respond',
   description: 'Không tài liệu nội bộ nào trả lời được: trả lời theo tài liệu bên ngoài, ghi rõ là tham khảo',
   last_answered: true},
  {id: 'R8_tu_choi', priority: 8, action: 'refuse',
   description: 'Đã thử hết công cụ mà không đủ căn cứ'}
] AS row
MERGE (r:AgentRule {id: row.id})
SET r += row;
