# Truy vết câu hỏi qua RAG và KB

Sinh bởi `ai-service/scripts/23_trace_question.py` trên hệ thống đang chạy; số dòng mã đọc từ mã nguồn lúc chạy.

## Mã nguồn của từng bước

| Bước | Vị trí |
|---|---|
| Cấu hình kết nối Neo4j (biến môi trường NEO4J_URI) | `ai-service/app/config.py:109` |
| Tạo Neo4jStore từ cấu hình | `ai-service/app/knowledge_graph/service.py:33` |
| Mở driver Bolt tới Neo4j | `ai-service/app/knowledge_graph/store.py:14` |
| Mọi truy vấn Cypher đi qua | `ai-service/app/knowledge_graph/store.py:28-30` |
| API nhận câu hỏi | `ai-service/app/api/v1/chat.py:38-70` |
| Tác tử: chọn luật, gọi công cụ | `ai-service/app/agent/agent.py:53-102` |
| Chọn luật tác tử bằng Cypher | `ai-service/app/knowledge_graph/cypher/09_inference.cypher:249` |
| Đọc giá trị thuộc tính đã giải quyết mâu thuẫn | `ai-service/app/knowledge_graph/cypher/05_retrieval.cypher:102` |
| RAG: truy xuất vector + đồ thị | `ai-service/app/rag_service.py:83-149` |
| Tìm ứng viên đồ thị (Python) | `ai-service/app/knowledge_graph/service.py:173-257` |
| Ứng viên theo thực thể | `ai-service/app/knowledge_graph/cypher/05_retrieval.cypher:15` |
| Mở rộng theo dẫn chiếu điều khoản | `ai-service/app/knowledge_graph/cypher/05_retrieval.cypher:44` |
| Mở rộng theo thực thể chung | `ai-service/app/knowledge_graph/cypher/05_retrieval.cypher:63` |
| Hàng Neo4j -> hit cùng dạng Qdrant | `ai-service/app/knowledge_graph/service.py:137-170` |
| Trộn RRF | `ai-service/app/knowledge_graph/pipeline.py:149-187` |
| Dựng ngữ cảnh và trích dẫn | `ai-service/app/rag_service.py:151-206` |

## Vốn điều lệ của công ty là bao nhiêu?

Vai trò người hỏi: `['EMPLOYEE']`. Mô hình: `kb-attribute`.

### 1. Tác tử chọn luật

| Bước | Luật | Hành động | Kết quả |
|---|---|---|---|
| 1 | R3_thuoc_tinh_mot_gia_tri | `kb_attribute` | found |
| 2 | R4_thuoc_tinh_da_co | `respond` |  |

### 2. Truy vấn Cypher đã gửi tới Neo4j

**1. `ONTOLOGY_READ`** (`ai-service/app/knowledge_graph/cypher/09_inference.cypher:275`): trả về 1 hàng

```text
params: {}
row 1: {"aliases": [{"kind": "full", "excluded_after": [], "alias": "Chủ tịch Hội đồng Quản trị", "canonical": "Chủ tịch Hội đồng Quản trị", "lang": "vi", "type": "chuc_danh"}, {"kind": "full", "excluded_after": [], "alias": "Chủ tịch HĐQT", "canonical": "Chủ tịch Hội đồng Quản trị", "lang": "vi", "type": "chuc_danh"}, {"kin…
```

**2. `SELECT_AGENT_RULE`** (`ai-service/app/knowledge_graph/cypher/09_inference.cypher:249`): trả về 1 hàng

```text
params: {"obs": {"content_words": 9, "attribute": "Vốn điều lệ", "article": null, "entities": ["Vốn điều lệ"]}, "state": {"graph_available": true, "last_action": null, "last_answered": null, "attribute_found": "unknown", "tried": []}, "flags": ["AGENT_ENABLED", "GRAPH_ENABLED", "LLM_VERIFY_ANSWERS"]}
row 1: {"id": "R3_thuoc_tinh_mot_gia_tri", "priority": 3, "action": "kb_attribute", "description": "Hỏi giá trị của thuộc tính chỉ có một giá trị (vốn điều lệ, mệnh giá): đọc giá trị đã giải quyết mâu thuẫn trong KB"}
```

**3. `ATTRIBUTE_VALUES`** (`ai-service/app/knowledge_graph/cypher/05_retrieval.cypher:102`): trả về 14 hàng

```text
params: {"attribute": "Vốn điều lệ", "roles": ["EMPLOYEE"]}
row 1: {"value": 13074049490000, "unit": "VND", "status": "accepted", "confidence": 0.9, "flags": [], "text": "Vốn Điều Lệ của Công Ty là 13.074.049.490.000 VNĐ (Bằng chữ: Mười ba nghìn không trăm bảy mươi bốn t} không trăm bỗn mươi chín triệu bốn trăm chín mươi nghìn…", "chunk_id": "chk-bbbad0fb8b7f7715", "page": 8, "page_e…
row 2: {"value": 10623648220000, "unit": "VND", "status": "superseded", "confidence": 0.9, "flags": [], "text": "Vốn Điều Lệ của Công Ty là 10.623.648.220.000 đồng (Bằng chữ: Mười nghìn sáu trăm hai mươi ba tỷ sáu trăm bốn mươi tám triệu hai trăm hai mươi nghìn đồng).", "chunk_id": "chk-03666f7e5d7577fd", "page": 7, "page_en…
row 3: {"value": 7355531790000, "unit": "VND", "status": "superseded", "confidence": 0.45, "flags": ["lech_so_co_phan_x_menh_gia"], "text": "_ Vốn Điều Lệ của Công Ty là 7.355.531.790.000 đồng (Bằng chữ: Bảy nghìn ba trăm năm mươi lăm tỷ năm trăm ba mươi mốt triệu bảy trăm chín mươi nghìn đồng).", "chunk_id": "chk-d6757f5bda…
row 4: {"value": 7355531790000, "unit": "VND", "status": "superseded", "confidence": 0.9, "flags": [], "text": "_ Vốn Điều Lệ của Công Ty là 7.355.531.790.000 đồng (Bằng chữ: Bảy nghìn ba trăm năm mươi lăm tỷ năm trăm ba mươi mốt triệu bảy trăm chín mươi nghìn đồng).", "chunk_id": "chk-217c9e4f688adef4", "page": 1, "page_end…
row 5: {"value": 7274618790000, "unit": "VND", "status": "superseded", "confidence": 0.9, "flags": [], "text": "_ Vốn Điều Lệ của Công Ty là 7.274.618.790.000 đồng (Bảy nghìn hai trăm bảy mươi bốn tỳ sáu trăm ba mười tám triệu bảy trăm chín mươi nghìn đông).", "chunk_id": "chk-b4085bd50637ef0c", "page": 1, "page_end": 1, "se…
```

**4. `SELECT_AGENT_RULE`** (`ai-service/app/knowledge_graph/cypher/09_inference.cypher:249`): trả về 1 hàng

```text
params: {"obs": {"content_words": 9, "attribute": "Vốn điều lệ", "article": null, "entities": ["Vốn điều lệ"]}, "state": {"graph_available": true, "last_action": "kb_attribute", "last_answered": null, "attribute_found": "true", "tried": []}, "flags": ["AGENT_ENABLED", "GRAPH_ENABLED", "LLM_VERIFY_ANSWERS"]}
row 1: {"id": "R4_thuoc_tinh_da_co", "priority": 4, "action": "respond", "description": "KB đã có giá trị được chấp nhận cho thuộc tính"}
```

### 5. Câu trả lời

Vốn điều lệ hiện hành là **13.074.049.490.000 đồng**, theo Dieu le cong ty 2026 (năm 2026) [1]. Các văn bản cũ hơn ghi giá trị khác: 10.623.648.220.000 đồng (Dieu le cong ty 2025, năm 2025) [2]; 7.355.531.790.000 đồng (Phu luc sua doi dieu le lan 5 1, ngày 05/09/2024) [3]. Những giá trị này đã được thay thế vì có văn bản hiệu lực mới hơn.

| # | Nguồn | Tài liệu | Mở bằng | Trang |
|---|---|---|---|---|
| 1 | pdf | Dieu le cong ty 2026 | data/documents/dieu_le_cong_ty/Dieu_le_cong_ty_2026.pdf | Trang 8 → 9 |
| 2 | pdf | Dieu le cong ty 2025 | data/documents/dieu_le_cong_ty/Dieu_le_cong_ty_2025.pdf | Trang 7 → 8 |
| 3 | pdf | Phu luc sua doi dieu le lan 5 1 | data/documents/dieu_le_sua_doi/Phu_luc_sua_doi_dieu_le_lan_5_1.pdf | Trang 1 |

## Ngày 10/6/2015 công ty đổi tên thành gì?

Vai trò người hỏi: `['EMPLOYEE']`. Mô hình: `gemini-3.5-flash-fallback`.

### 1. Tác tử chọn luật

| Bước | Luật | Hành động | Kết quả |
|---|---|---|---|
| 1 | R7_mac_dinh_vector | `retrieve:flat_rag` | gate_refused |
| 2 | R8_thu_lai_mo_rong | `retrieve:hybrid_rag` | answered |
| 3 | R2_tra_loi_xong | `respond` |  |

### 2. Truy vấn Cypher đã gửi tới Neo4j

**1. `SELECT_AGENT_RULE`** (`ai-service/app/knowledge_graph/cypher/09_inference.cypher:249`): trả về 1 hàng

```text
params: {"obs": {"content_words": 9, "attribute": null, "article": null, "entities": []}, "state": {"graph_available": true, "last_action": null, "last_answered": null, "attribute_found": "unknown", "tried": []}, "flags": ["AGENT_ENABLED", "GRAPH_ENABLED", "LLM_VERIFY_ANSWERS"]}
row 1: {"id": "R7_mac_dinh_vector", "priority": 7, "action": "retrieve:flat_rag", "description": "Không có thực thể nào: vector search là đủ, bỏ chi phí truy vấn đồ thị"}
```

**2. `SELECT_AGENT_RULE`** (`ai-service/app/knowledge_graph/cypher/09_inference.cypher:249`): trả về 1 hàng

```text
params: {"obs": {"content_words": 9, "attribute": null, "article": null, "entities": []}, "state": {"graph_available": true, "last_action": "retrieve:flat_rag", "last_answered": false, "attribute_found": "unknown", "tried": ["flat_rag"]}, "flags": ["AGENT_ENABLED", "GRAPH_ENABLED", "LLM_VERIFY_ANSWERS"]}
row 1: {"id": "R8_thu_lai_mo_rong", "priority": 8, "action": "retrieve:hybrid_rag", "description": "Vector search bị cổng bằng chứng từ chối: thử lại với truy xuất lai"}
```

**3. `ENTITY_NAMES`** (`ai-service/app/knowledge_graph/cypher/05_retrieval.cypher:93`): trả về 291 hàng

```text
params: {"kb_id": "KB", "limit": 5000}
row 1: {"name": ", Hiệu lực nghị quyết của Đại Hội đồng Cổ đông"}
row 2: {"name": "1/2/2021"}
row 3: {"name": "1/4/2021"}
row 4: {"name": "1/7/2015"}
row 5: {"name": "10/2/2026"}
```

**4. `SIMILAR_ENTITIES`** (`ai-service/app/knowledge_graph/cypher/05_retrieval.cypher:86`): trả về 5 hàng

```text
params: {"vector": "<vector 384 chiều>", "min_score": 0.9, "k": 5}
row 1: {"name": "_ tên, hình thức, trụ sở, đại diện theo pháp luật, chi", "score": 0.9201520681381226}
row 2: {"name": "Tên, hình thức, trụ sở, đại diện theo pháp luật, chi nhánh,", "score": 0.9188686609268188}
row 3: {"name": "Cuộc họp của Hội đồng Quản trị", "score": 0.9173674583435059}
row 4: {"name": "Tên, hình thức, trụ sở, đại diện theo pháp luật, chi", "score": 0.9167450666427612}
row 5: {"name": "Người đại diện theo ủy quyền š84690393).HDA2E4:44G148S29150198E045004G3148431810IANG82001444400108400/80005//84 15", "score": 0.9162079095840454}
```

**5. `ALIASES_OF`** (`ai-service/app/knowledge_graph/cypher/03_merge_and_resolve.cypher:55`): trả về 3 hàng

```text
params: {"names": ["10/6/2015", "Cuộc họp của Hội đồng Quản trị", "Người đại diện theo ủy quyền š84690393).HDA2E4:44G148S29150198E045004G3148431810IANG82001444400108400/80005//84 15", "Tên, hình thức, trụ sở, đại diện theo pháp luật, chi", "Tên, hình thức, trụ sở, đại diện theo pháp luật, chi nhánh,", "_ tên, hình thức, trụ s…
row 1: {"name": "Tên, hình thức, trụ sở, đại diện theo pháp luật, chi nhánh,"}
row 2: {"name": "_ tên, hình thức, trụ sở, đại diện theo pháp luật, chi"}
row 3: {"name": "Tên, hình thức, trụ sở, đại diện theo pháp luật, chi"}
```

**6. `GRAPH_CANDIDATES`** (`ai-service/app/knowledge_graph/cypher/05_retrieval.cypher:15`): trả về 12 hàng

```text
params: {"names": ["10/6/2015", "Cuộc họp của Hội đồng Quản trị", "Người đại diện theo ủy quyền š84690393).HDA2E4:44G148S29150198E045004G3148431810IANG82001444400108400/80005//84 15", "Tên, hình thức, trụ sở, đại diện theo pháp luật, chi", "Tên, hình thức, trụ sở, đại diện theo pháp luật, chi nhánh,", "_ tên, hình thức, trụ s…
row 1: {"chunk_id": "chk-461f2a2b4bc70ecd", "content": "2015\n\n2015\n\nNgày 10/6/2015: Công ty thay đổi tên thành “CÔNG TY CỔ PHẦN HÀNG TIÊU DÙNG MASAN”\n\n12/2015: Công ty TNHH Một thành viên Masan Beverage – công ty …", "document_id": "doc-5c3871d97c6b83e5", "title": "Giới thiệu chung - Masan Consumer", "document_type": n…
row 2: {"chunk_id": "chk-74765981d38754a5", "content": "thành viên tham dự tối thiêu: các cuộc họp của Hội đồng Quản trị được coi là hợp lệ và được tiến hành khi có ít nhất ba phần tư (3⁄4) tông. số thành viên Hội…", "document_id": "doc-48c57ae09937ff38", "title": "Quy che quan tri cong ty", "document_type": null, "source_ty…
row 3: {"chunk_id": "doc-84202bc4-4a22-46fa-8e7c-2ba11e857b68-v6-c57", "content": "Điều 29. Cuộc họp của Hội đồng Quản trị 1. Họp bầu Chủ tịch: trường hợp Hội đồng Quản trị bầu. Chủ tịch thì cuộc họp đầu tiên của nhiệm kỳ Hội đồng Quản trị …", "document_id": "84202bc4-4a22-46fa-8e7c-2ba11e857b68", "title": "Điều lệ công ty -…
row 4: {"chunk_id": "doc-84202bc4-4a22-46fa-8e7c-2ba11e857b68-v6-c59", "content": "nhiệm vê những thiệt hại xảy ra đối với Công {y; và trong trường hợp đó, những người đề nghị tô chức cuộc họp theo quy định tại khoản 3 Điều 29 trên đây có t…", "document_id": "84202bc4-4a22-46fa-8e7c-2ba11e857b68", "title": "Điều lệ công ty -…
row 5: {"chunk_id": "doc-84202bc4-4a22-46fa-8e7c-2ba11e857b68-v6-c60", "content": "10. bao gồm cả uý quyền. Trường hợp không đủ số thành viên dự họp theo quy định tại Điều này, cuộc họp phải được triệu tập lại trong thời hạn bảy ngày kê từ …", "document_id": "84202bc4-4a22-46fa-8e7c-2ba11e857b68", "title": "Điều lệ công ty -…
```

**7. `EXPAND_REFERENCES`** (`ai-service/app/knowledge_graph/cypher/05_retrieval.cypher:44`): trả về 2 hàng

```text
params: {"seed_ids": ["doc-84202bc4-4a22-46fa-8e7c-2ba11e857b68-v6-c80", "doc-1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7-v1-c45", "doc-1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7-v1-c4", "doc-84202bc4-4a22-46fa-8e7c-2ba11e857b68-v6-c5", "doc-1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7-v1-c28"], "limit": 12, "source_type": null, "document_id": nu…
row 1: {"chunk_id": "doc-1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7-v1-c23", "content": "Quyết định các hợp đồng mua, bán, vay, cho vay và hợp đồng khác có giá trị bằng hoặc lớn hơn 35% tổng giá trị tài sản của Công ty được ghi trong báo cáo tài …", "document_id": "1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7", "title": "Quy chế hoạt động…
row 2: {"chunk_id": "doc-1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7-v1-c27", "content": "Điều 14. Nhiệm vụ và quyền hạn của Hội đồng Quản trị trong việc phê duyệt, ký kết 1. hợp đồng giao dịch giữa Công ty với người có liên quan Hội đồng Quản trị…", "document_id": "1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7", "title": "Quy chế hoạt động…
```

**8. `EXPAND_SHARED_ENTITIES`** (`ai-service/app/knowledge_graph/cypher/05_retrieval.cypher:63`): trả về 0 hàng

```text
params: {"max_df": 25, "seed_ids": ["doc-84202bc4-4a22-46fa-8e7c-2ba11e857b68-v6-c80", "doc-1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7-v1-c45", "doc-1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7-v1-c4", "doc-84202bc4-4a22-46fa-8e7c-2ba11e857b68-v6-c5", "doc-1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7-v1-c28"], "limit": 12, "source_type": null, "do…
```

**9. `SELECT_AGENT_RULE`** (`ai-service/app/knowledge_graph/cypher/09_inference.cypher:249`): trả về 1 hàng

```text
params: {"obs": {"content_words": 9, "attribute": null, "article": null, "entities": []}, "state": {"graph_available": true, "last_action": "retrieve:hybrid_rag", "last_answered": true, "attribute_found": "unknown", "tried": ["flat_rag", "hybrid_rag"]}, "flags": ["AGENT_ENABLED", "GRAPH_ENABLED", "LLM_VERIFY_ANSWERS"]}
row 1: {"id": "R2_tra_loi_xong", "priority": 2, "action": "respond", "description": "Lần truy xuất trước đã có câu trả lời qua cổng bằng chứng"}
```

### 3. Truy xuất `flat_rag`

**Vector (Qdrant)** (60, hiện 5 đầu):

| # | chunk_id | Nguồn | Tài liệu | Qua | Điểm |
|---|---|---|---|---|---|
| 1 | `doc-84202bc4-4a22-46fa-8e7c-2ba11e857b68-v6-c80` | upload | Điều lệ công ty - 2021 | vector | 1.5225 |
| 2 | `doc-1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7-v1-c45` | upload | Quy chế hoạt động Hội đồng Quản trị | vector | 1.5103 |
| 3 | `doc-1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7-v1-c4` | upload | Quy chế hoạt động Hội đồng Quản trị | vector | 1.4444 |
| 4 | `doc-84202bc4-4a22-46fa-8e7c-2ba11e857b68-v6-c5` | upload | Điều lệ công ty - 2021 | vector | 1.4364 |
| 5 | `doc-1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7-v1-c28` | upload | Quy chế hoạt động Hội đồng Quản trị | vector | 1.421 |

**Đồ thị (Neo4j):** không có.

**Sau trộn RRF (và rerank)** (60, hiện 5 đầu):

| # | chunk_id | Nguồn | Tài liệu | Qua | Điểm |
|---|---|---|---|---|---|
| 1 | `doc-84202bc4-4a22-46fa-8e7c-2ba11e857b68-v6-c4` | upload | Điều lệ công ty - 2021 | vector | 1.3322 |
| 2 | `doc-1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7-v1-c4` | upload | Quy chế hoạt động Hội đồng Quản trị | vector | 1.4444 |
| 3 | `doc-1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7-v1-c45` | upload | Quy chế hoạt động Hội đồng Quản trị | vector | 1.5103 |
| 4 | `doc-e5b75091-0c6c-48d5-bc95-e1a3cfa6681a-v1-c35` | upload | Thỏa ước lao động tập thể | vector | 1.4035 |
| 5 | `doc-84202bc4-4a22-46fa-8e7c-2ba11e857b68-v6-c5` | upload | Điều lệ công ty - 2021 | vector | 1.4364 |

### 3. Truy xuất `hybrid_rag`

**Vector (Qdrant)** (60, hiện 5 đầu):

| # | chunk_id | Nguồn | Tài liệu | Qua | Điểm |
|---|---|---|---|---|---|
| 1 | `doc-84202bc4-4a22-46fa-8e7c-2ba11e857b68-v6-c80` | upload | Điều lệ công ty - 2021 | vector | 1.5225 |
| 2 | `doc-1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7-v1-c45` | upload | Quy chế hoạt động Hội đồng Quản trị | vector | 1.5103 |
| 3 | `doc-1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7-v1-c4` | upload | Quy chế hoạt động Hội đồng Quản trị | vector | 1.4444 |
| 4 | `doc-84202bc4-4a22-46fa-8e7c-2ba11e857b68-v6-c5` | upload | Điều lệ công ty - 2021 | vector | 1.4364 |
| 5 | `doc-1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7-v1-c28` | upload | Quy chế hoạt động Hội đồng Quản trị | vector | 1.421 |

**Đồ thị (Neo4j)** (14, hiện 5 đầu):

| # | chunk_id | Nguồn | Tài liệu | Qua | Điểm |
|---|---|---|---|---|---|
| 1 | `chk-461f2a2b4bc70ecd` | web | Giới thiệu chung - Masan Consumer | entity | 0.63 |
| 2 | `chk-74765981d38754a5` | pdf | Quy che quan tri cong ty | entity | 0.61 |
| 3 | `doc-84202bc4-4a22-46fa-8e7c-2ba11e857b68-v6-c57` | upload | Điều lệ công ty - 2021 | entity | 0.61 |
| 4 | `doc-84202bc4-4a22-46fa-8e7c-2ba11e857b68-v6-c59` | upload | Điều lệ công ty - 2021 | entity | 0.61 |
| 5 | `doc-84202bc4-4a22-46fa-8e7c-2ba11e857b68-v6-c60` | upload | Điều lệ công ty - 2021 | entity | 0.61 |

**Sau trộn RRF (và rerank)** (72, hiện 5 đầu):

| # | chunk_id | Nguồn | Tài liệu | Qua | Điểm |
|---|---|---|---|---|---|
| 1 | `doc-1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7-v1-c4` | upload | Quy chế hoạt động Hội đồng Quản trị | vector | 0.015873 |
| 2 | `doc-1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7-v1-c45` | upload | Quy chế hoạt động Hội đồng Quản trị | vector | 0.016129 |
| 3 | `doc-84202bc4-4a22-46fa-8e7c-2ba11e857b68-v6-c63` | upload | Điều lệ công ty - 2021 | entity | 0.014989 |
| 4 | `doc-e5b75091-0c6c-48d5-bc95-e1a3cfa6681a-v1-c35` | upload | Thỏa ước lao động tập thể | vector | 0.014706 |
| 5 | `doc-84202bc4-4a22-46fa-8e7c-2ba11e857b68-v6-c5` | upload | Điều lệ công ty - 2021 | vector | 0.015625 |

### 4. Cổng bằng chứng (select_evidence) và ngữ cảnh đưa vào LLM

- Đoạn được chọn `chk-461f2a2b4bc70ecd`: hạng 61/72 sau trộn, nguồn web, qua entity

```text
[1] Tài liệu: Giới thiệu chung - Masan Consumer | Vị trí: Trang 1 | Phả hệ: Văn bản chung
Nội dung: 2015 2015 Ngày 10/6/2015: Công ty thay đổi tên thành “CÔNG TY CỔ PHẦN HÀNG TIÊU DÙNG MASAN” 12/2015:
```

### 5. Câu trả lời

Theo quy định tại **Trang 1** [1]:

> 2015 2015 Ngày 10/6/2015: Công ty thay đổi tên thành “CÔNG TY CỔ PHẦN HÀNG TIÊU DÙNG MASAN” 12/2015:

*(Thông tin được trích xuất trực tiếp từ tài liệu đã lập chỉ mục)*

| # | Nguồn | Tài liệu | Mở bằng | Trang |
|---|---|---|---|---|
| 1 | web | Giới thiệu chung - Masan Consumer | https://masanconsumer.com/ve-masan-consumer/gioi-thieu-chung/ | Trang 1 |

## Điều 15 của Điều lệ quy định gì?

Vai trò người hỏi: `['EMPLOYEE']`. Mô hình: `gemini-3.5-flash-fallback`.

### 1. Tác tử chọn luật

| Bước | Luật | Hành động | Kết quả |
|---|---|---|---|
| 1 | R5_dan_chieu_dieu_khoan | `retrieve:hybrid_rag` | answered |
| 2 | R2_tra_loi_xong | `respond` |  |

### 2. Truy vấn Cypher đã gửi tới Neo4j

**1. `SELECT_AGENT_RULE`** (`ai-service/app/knowledge_graph/cypher/09_inference.cypher:249`): trả về 1 hàng

```text
params: {"obs": {"content_words": 8, "attribute": null, "article": "15", "entities": []}, "state": {"graph_available": true, "last_action": null, "last_answered": null, "attribute_found": "unknown", "tried": []}, "flags": ["AGENT_ENABLED", "GRAPH_ENABLED", "LLM_VERIFY_ANSWERS"]}
row 1: {"id": "R5_dan_chieu_dieu_khoan", "priority": 5, "action": "retrieve:hybrid_rag", "description": "Câu hỏi nêu số điều (Điều N): cần đồ thị để theo cạnh REFERENCES"}
```

**2. `ENTITY_NAMES`** (`ai-service/app/knowledge_graph/cypher/05_retrieval.cypher:93`): trả về 291 hàng

```text
params: {"kb_id": "KB", "limit": 5000}
row 1: {"name": ", Hiệu lực nghị quyết của Đại Hội đồng Cổ đông"}
row 2: {"name": "1/2/2021"}
row 3: {"name": "1/4/2021"}
row 4: {"name": "1/7/2015"}
row 5: {"name": "10/2/2026"}
```

**3. `SIMILAR_ENTITIES`** (`ai-service/app/knowledge_graph/cypher/05_retrieval.cypher:86`): trả về 5 hàng

```text
params: {"vector": "<vector 384 chiều>", "min_score": 0.9, "k": 5}
row 1: {"name": "Người đại diện theo ủy quyền š84690393).HDA2E4:44G148S29150198E045004G3148431810IANG82001444400108400/80005//84 15", "score": 0.9282965660095215}
row 2: {"name": "Ngày hiệu lực", "score": 0.9275399446487427}
row 3: {"name": "Nghị định 155/2020/NĐ-CP", "score": 0.9263324737548828}
row 4: {"name": "Quyền và nghĩa vụ của Hội đồng Quản trị.. Huererrrsersree.25", "score": 0.9211677312850952}
row 5: {"name": "Hiệu lực thi hành", "score": 0.9190093278884888}
```

**4. `ALIASES_OF`** (`ai-service/app/knowledge_graph/cypher/03_merge_and_resolve.cypher:55`): trả về 0 hàng

```text
params: {"names": ["Hiệu lực thi hành", "Nghị định 155/2020/NĐ-CP", "Ngày hiệu lực", "Người đại diện theo ủy quyền š84690393).HDA2E4:44G148S29150198E045004G3148431810IANG82001444400108400/80005//84 15", "Quyền và nghĩa vụ của Hội đồng Quản trị.. Huererrrsersree.25", "Điều 15"]}
```

**5. `GRAPH_CANDIDATES`** (`ai-service/app/knowledge_graph/cypher/05_retrieval.cypher:15`): trả về 12 hàng

```text
params: {"names": ["Hiệu lực thi hành", "Nghị định 155/2020/NĐ-CP", "Ngày hiệu lực", "Người đại diện theo ủy quyền š84690393).HDA2E4:44G148S29150198E045004G3148431810IANG82001444400108400/80005//84 15", "Quyền và nghĩa vụ của Hội đồng Quản trị.. Huererrrsersree.25", "Điều 15"], "kb_ids": ["KB"], "limit": 12, "source_type": nu…
row 1: {"chunk_id": "chk-3a39332c12179658", "content": "Điều 15. Người đại diện theo ủy quyên kiqgftidtitiEldoorbxgivsdrsbswgiclssdtbbgssgrzeecstizyotoeagitsyggzbttaqapsstdgsositriglgsErgoi 1ã", "document_id": "doc-7cc6deabfd149db7", "title": "Dieu le cong ty 2026", "document_type": null, "source_type": "pdf", "source_uri": …
row 2: {"chunk_id": "chk-25f13af77dd76878", "content": "Điều 15: Chế Độ Làm Việc, Nghỉ Ngơi Của Lao Động Nữ\n\n1. Thời gian làm việc khi mang thai, sau khi sinh _\\", "document_id": "doc-05799a901abb9399", "title": "Noi quy lao dong", "document_type": null, "source_type": "pdf", "source_uri": "data/documents/nhan_su_va_lao_d…
row 3: {"chunk_id": "chk-983961f074e9ea50", "content": "Điều 15. Người đại điện theo ủy quyền\n\nl. Người đại diện theo ủy quyền của Cổ đũng lả tổ chức được ủy quyền bằng văn bản theo quy định của Pháp luật và nhân …", "document_id": "doc-7cc6deabfd149db7", "title": "Dieu le cong ty 2026", "document_type": null, "source_type…
row 4: {"chunk_id": "chk-98eb541eee92f6b8", "content": "Điều 15. Người đại diện theo ủy quyền\n\n1. Người đại diện theo ủy quyền của Cổ đông là tổ chức được ủy quyền bằng văn bản theo quy định của Pháp luật và nhân …", "document_id": "doc-0392ec6a2b06d91e", "title": "Phu luc sua doi dieu le lan khac", "document_type": null, …
row 5: {"chunk_id": "chk-e42957abdec1822d", "content": "Điều 27. Quyền và nghĩa vụ của Hội đồng Quản trị.. Huererrrsersree.25", "document_id": "doc-7cc6deabfd149db7", "title": "Dieu le cong ty 2026", "document_type": null, "source_type": "pdf", "source_uri": "data/documents/dieu_le_cong_ty/Dieu_le_cong_ty_2026.pdf", "page_st…
```

**6. `EXPAND_REFERENCES`** (`ai-service/app/knowledge_graph/cypher/05_retrieval.cypher:44`): trả về 0 hàng

```text
params: {"seed_ids": ["doc-84202bc4-4a22-46fa-8e7c-2ba11e857b68-v6-c38", "doc-1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7-v1-c29", "doc-e5b75091-0c6c-48d5-bc95-e1a3cfa6681a-v1-c15", "doc-e5b75091-0c6c-48d5-bc95-e1a3cfa6681a-v1-c19", "doc-1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7-v1-c4"], "limit": 12, "source_type": null, "document_id": n…
```

**7. `EXPAND_SHARED_ENTITIES`** (`ai-service/app/knowledge_graph/cypher/05_retrieval.cypher:63`): trả về 0 hàng

```text
params: {"max_df": 25, "seed_ids": ["doc-84202bc4-4a22-46fa-8e7c-2ba11e857b68-v6-c38", "doc-1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7-v1-c29", "doc-e5b75091-0c6c-48d5-bc95-e1a3cfa6681a-v1-c15", "doc-e5b75091-0c6c-48d5-bc95-e1a3cfa6681a-v1-c19", "doc-1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7-v1-c4"], "limit": 12, "source_type": null, "d…
```

**8. `SELECT_AGENT_RULE`** (`ai-service/app/knowledge_graph/cypher/09_inference.cypher:249`): trả về 1 hàng

```text
params: {"obs": {"content_words": 8, "attribute": null, "article": "15", "entities": []}, "state": {"graph_available": true, "last_action": "retrieve:hybrid_rag", "last_answered": true, "attribute_found": "unknown", "tried": ["hybrid_rag"]}, "flags": ["AGENT_ENABLED", "GRAPH_ENABLED", "LLM_VERIFY_ANSWERS"]}
row 1: {"id": "R2_tra_loi_xong", "priority": 2, "action": "respond", "description": "Lần truy xuất trước đã có câu trả lời qua cổng bằng chứng"}
```

### 3. Truy xuất `hybrid_rag`

**Vector (Qdrant)** (60, hiện 5 đầu):

| # | chunk_id | Nguồn | Tài liệu | Qua | Điểm |
|---|---|---|---|---|---|
| 1 | `doc-84202bc4-4a22-46fa-8e7c-2ba11e857b68-v6-c38` | upload | Điều lệ công ty - 2021 | vector | 2.0786 |
| 2 | `doc-1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7-v1-c29` | upload | Quy chế hoạt động Hội đồng Quản trị | vector | 1.9274 |
| 3 | `doc-e5b75091-0c6c-48d5-bc95-e1a3cfa6681a-v1-c15` | upload | Thỏa ước lao động tập thể | vector | 1.6025 |
| 4 | `doc-e5b75091-0c6c-48d5-bc95-e1a3cfa6681a-v1-c19` | upload | Thỏa ước lao động tập thể | vector | 1.5966 |
| 5 | `doc-1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7-v1-c4` | upload | Quy chế hoạt động Hội đồng Quản trị | vector | 1.5058 |

**Đồ thị (Neo4j)** (12, hiện 5 đầu):

| # | chunk_id | Nguồn | Tài liệu | Qua | Điểm |
|---|---|---|---|---|---|
| 1 | `chk-3a39332c12179658` | pdf | Dieu le cong ty 2026 | entity | 0.63 |
| 2 | `chk-25f13af77dd76878` | pdf | Noi quy lao dong | entity | 0.63 |
| 3 | `chk-983961f074e9ea50` | pdf | Dieu le cong ty 2026 | entity | 0.63 |
| 4 | `chk-98eb541eee92f6b8` | pdf | Phu luc sua doi dieu le lan khac | entity | 0.63 |
| 5 | `chk-e42957abdec1822d` | pdf | Dieu le cong ty 2026 | entity | 0.61 |

**Sau trộn RRF (và rerank)** (70, hiện 5 đầu):

| # | chunk_id | Nguồn | Tài liệu | Qua | Điểm |
|---|---|---|---|---|---|
| 1 | `doc-84202bc4-4a22-46fa-8e7c-2ba11e857b68-v6-c38` | upload | Điều lệ công ty - 2021 | entity | 0.019379 |
| 2 | `doc-1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7-v1-c29` | upload | Quy chế hoạt động Hội đồng Quản trị | entity | 0.019159 |
| 3 | `doc-84202bc4-4a22-46fa-8e7c-2ba11e857b68-v6-c7` | upload | Điều lệ công ty - 2021 | vector | 0.015152 |
| 4 | `doc-1cb5c2d8-7a56-46b0-b65f-4c3650a27fb7-v1-c27` | upload | Quy chế hoạt động Hội đồng Quản trị | vector | 0.014925 |
| 5 | `doc-e5b75091-0c6c-48d5-bc95-e1a3cfa6681a-v1-c5` | upload | Thỏa ước lao động tập thể | vector | 0.014286 |

### 4. Cổng bằng chứng (select_evidence) và ngữ cảnh đưa vào LLM

- Đoạn được chọn `doc-84202bc4-4a22-46fa-8e7c-2ba11e857b68-v6-c38`: hạng 1/70 sau trộn, nguồn upload, qua entity

```text
[1] Tài liệu: Điều lệ công ty - 2021 | Vị trí: Trang 13 | Phả hệ: CHƯƠNG VI CỎ ĐÔNG VÀ ĐẠI HỘI ĐÒNG CỎ ĐÔNG > Điều 15. Người đại diện theo ủy quyền
Nội dung: Điều 15. Người đại diện theo ủy quyền 1. Người đại diện theo ủy quyền của Cô đông là tổ chức được ủy quyền bằng văn bản theo quy định của Pháp luật và nhân danh Cổ đông đó thực hiện quyên và nghĩa vụ theo quy định của Điều lệ này và Luật doanh nghiệp. Việc cử Người đại diện theo ủy quyền thực hiện theo quy định sau đây:
```

### 5. Câu trả lời

Theo quy định tại **Điều 15. Người đại diện theo ủy quyền (Trang 13)** [1]:

> Điều 15. Người đại diện theo ủy quyền 1. Người đại diện theo ủy quyền của Cô đông là tổ chức được ủy quyền bằng văn bản theo quy định của Pháp luật và nhân danh Cổ đông đó thực hiện quyên và nghĩa vụ theo quy định của Điều lệ này và Luật doanh nghiệp. Việc cử Người đại diện theo ủy quyền thực hiện theo quy định sau đây:

*(Thông tin được trích xuất trực tiếp từ tài liệu đã lập chỉ mục)*

| # | Nguồn | Tài liệu | Mở bằng | Trang |
|---|---|---|---|---|
| 1 | upload | Điều lệ công ty - 2021 | upload:84202bc4-4a22-46fa-8e7c-2ba11e857b68 | Trang 13 |
