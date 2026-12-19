# BÁO CÁO TOÀN BỘ SỐ LIỆU LUỒNG TRÍCH XUẤT VÀ ÁNH XẠ KỸ NĂNG (ESCO MAPPING)
## DÀNH RIÊNG CHO CHƯƠNG TRÌNH ĐÀO TẠO HỆ THỐNG THÔNG TIN (MÃ NGÀNH: 7480104)
*Tài liệu dữ kiện & số liệu thực nghiệm phục vụ viết bài báo Nghiên cứu Khoa học (NCKH 2026)*

---

## 1. THÔNG TIN ĐỊNH DANH CHƯƠNG TRÌNH ĐÀO TẠO (CTĐT)

- **Tên chương trình (Tiếng Việt):** Hệ thống thông tin
- **Tên chương trình (Tiếng Anh):** Information Systems
- **Mã ngành đào tạo:** `7480104`
- **Bậc đào tạo:** Đại học chính quy (Bachelor of Science)
- **Phiên bản CTĐT:** `v1`
- **Tập tin cấu trúc CTĐT gốc:** `src/contract/ctdt/7480104/CTDT_7480104.json`

---

## 2. THỐNG KÊ QUY MÔ HỌC PHẦN & ĐỀ CƯƠNG CHI TIẾT (COURSE & SYLLABUS AUDIT)

| Chỉ số học phần | Số lượng | Tỷ lệ / Ghi chú |
| :--- | :---: | :--- |
| **Tổng số học phần trong khung CTĐT HTTT** | **117** | Toàn bộ môn học trong cấu trúc khung chương trình HTTT |
| **Số nhóm học phần (`NhomHocPhan`)** | **39** | Gồm khối bắt buộc, tự chọn chuyên ngành, tự chọn đại cương |
| **Số môn có đề cương chi tiết trong Contract** | **60** | Có đầy đủ 4 hợp đồng JSON: `hoc_phan`, `clo`, `muc_tieu`, `bai_hoc` |
| **Số môn chuyên ngành HTTT chạy qua Pipeline** | **51** | Các học phần cơ sở ngành, chuyên ngành HTTT (sau Cổng Mật độ Miền) |
| **Số môn thiếu đề cương chi tiết** | **57** | Chủ yếu là các môn Giáo dục thể chất, Ngoại ngữ 2 (`MISSING_COURSES.md`) |
| **Tổng số môn trong toàn bộ CSDL (`HocPhan.csv`)** | **129** | 51 môn CNTT/HTTT + 77 môn Đại cương/Ngoại ngữ + 1 ĐMST (`AA6040`) |

---

## 3. THỐNG KÊ TOÀN CỤC ĐỒ THỊ TRI THỨC PHẠM VI CTĐT HTTT (HTTT KNOWLEDGE GRAPH)

Dữ liệu được trích xuất và đo lường trực tiếp từ cơ sở dữ liệu đồ thị của CTĐT Hệ thống thông tin:

### 3.1. Thống kê Thực thể (Nodes) — Tổng cộng: 3,158 Nodes
| Nhãn thực thể (Node Label) | Số lượng Nodes | Định nghĩa học thuật |
| :--- | :---: | :--- |
| **`ChuongTrinhDaoTao`** | **1** | Chương trình đào tạo Hệ thống thông tin (`7480104`) |
| **`NhomHocPhan`** | **39** | Nhóm kiến thức bắt buộc / tự chọn của CTĐT HTTT |
| **`HocPhan`** | **117** | Toàn bộ các môn học thuộc CTĐT HTTT |
| **`Bai` (Lesson)** | **699** | Nội dung chi tiết các bài học/chương mục từ đề cương |
| **`CLO` (Course Learning Outcomes)** | **159** | Chuẩn đầu ra chi tiết của các môn học HTTT |
| **`MucTieuHocPhan` (Objectives)** | **108** | Mục tiêu học phần (kiến thức, kỹ năng, tự chủ) |
| **`ConceptTag` (Extracted Mentions)** | **1,679** | Các khái niệm công nghệ, từ khóa kỹ thuật bóc tách từ đề cương |
| **`KyNangESCO` (Mapped Skills)** | **326** | Số kỹ năng nghề nghiệp chuẩn Châu Âu liên kết với HTTT |
| **`NgheNghiepESCO` (Target Occupations)** | **30** | 30 vị trí việc làm mục tiêu thuộc lĩnh vực CNTT/HTTT |
| **TỔNG CỘNG THỰC THỂ (NODES)** | **3,158** | **Thực thể liên quan trực tiếp đến phạm vi CTĐT HTTT** |

---

### 3.2. Thống kê Quan hệ (Edges / Triples) — Tổng cộng: 20,808 Triples
| Tên quan hệ (Relationship Type) | Số lượng Cạnh | Ý nghĩa ngữ nghĩa trong Đồ thị Tri thức |
| :--- | :---: | :--- |
| **`rel_HAS_COURSE`** | **117** | Chương trình đào tạo liên kết đến các học phần |
| **`rel_BELONGS_TO`** | **221** | Học phần thuộc về nhóm học phần trong CTĐT |
| **`rel_HAS_LESSON`** | **699** | Học phần bao hàm các bài học chi tiết |
| **`rel_HAS_CLO`** | **159** | Học phần có các chuẩn đầu ra tương ứng |
| **`rel_HAS_OBJECTIVE`** | **108** | Học phần có các mục tiêu đào tạo cụ thể |
| **`rel_TIEN_QUYET`** | **40** | Quan hệ tiên quyết học vụ giữa các môn trong HTTT |
| **`rel_HOC_TRUOC`** | **17** | Quan hệ học trước giữa các môn trong HTTT |
| **`rel_HAS_CONCEPT`** | **2,186** | Học phần bao hàm khái niệm công nghệ/từ khóa |
| **`rel_EVIDENCE_FOR`** | **13,848** | Khái niệm đóng vai trò bằng chứng cho kỹ năng ESCO |
| **`rel_TEACHES_SKILL`** | **366** | Giảng dạy trực tiếp Kỹ năng (chuẩn type `skill`, không đè lấn) |
| **`rel_TEACHES_KNOWLEDGE`** | **360** | Giảng dạy trực tiếp Kiến thức (chuẩn type `knowledge`, không đè lấn) |
| **`rel_SUPPORTS_SKILL`** | **13** | Bổ trợ Kỹ năng (đơn định, không trùng với TEACHES) |
| **`rel_SUPPORTS_KNOWLEDGE`** | **238** | Bổ trợ Kiến thức (đơn định, không trùng với TEACHES) |
| **`rel_REQUIRES_ESSENTIAL`** | **846** | Yêu cầu kỹ năng thiết yếu từ 30 nghề nghiệp ESCO mục tiêu |
| **`rel_REQUIRES_OPTIONAL`** | **1,590** | Yêu cầu kỹ năng tùy chọn từ 30 nghề nghiệp ESCO mục tiêu |
| **TỔNG CỘNG QUAN HỆ (TRIPLES)** | **20,808** | **Số lượng chính xác của 15 loại quan hệ trong phạm vi CTĐT HTTT** |

*Ghi chú: Toàn bộ liên kết Môn học – Kỹ năng ESCO chuẩn tắc (`TEACHES` + `SUPPORTS`) đạt **977 quan hệ đơn định** (100% không mâu thuẫn).*

---

## 4. THỐNG KÊ TAXONOMY NGHỀ NGHIỆP MỤC TIÊU (TARGET ESCO TAXONOMY)

- **Số nghề nghiệp mục tiêu:** **30 vị trí việc làm IT/HTTT** đại diện (Data Analyst, Business Analyst, Database Administrator, Enterprise Architect, Systems Analyst, Software Engineer, Web Developer,...).
- **Tổng số kỹ năng chuẩn ESCO trong không gian mục tiêu:** **692 kỹ năng** (gồm 403 `skill/competence` và 289 `knowledge`).
- **Tổng số quan hệ tuyển dụng yêu cầu kỹ năng:** **2,436 quan hệ** (846 thiết yếu `REQUIRES_ESSENTIAL` + 1,590 tùy chọn `REQUIRES_OPTIONAL`).

---

## 5. THIẾT KẾ THỰC NGHIỆM & KẾT QUẢ ĐÁNH GIÁ (EVALUATION ON BENCHMARK)

Quá trình thẩm định được thực hiện trên **5 học phần nòng cốt đại diện cho CTĐT Hệ thống thông tin**:
`SC6014` *(CSDL)*, `IT6204` *(CNPM)*, `SC6206` *(HQT CSDL)*, `SC6268` *(Phát triển ứng dụng Web)*, `SC6236` *(Kiến trúc doanh nghiệp & HTTT)*.

### 5.1. Đánh giá Cốt lõi: Mức độ Liên kết Môn học – Kỹ năng (Course-to-Skill Linkage trên 125 Nhãn Vàng Gộp)

Áp dụng giao thức chuẩn **Depth-$k$ Multi-system Pooling ($k=10$)** trên 4 luồng trích xuất (BM25, Dense MPNet, LLM Mention, Pipeline v2) và thẩm định mù 72 ứng viên mới $\rightarrow$ xác lập tập nhãn vàng gộp **125 liên kết kỹ năng**:

| Hệ thống Thử nghiệm (System) | Số cặp Dự đoán | True Positives (TP) | False Positives (FP) | False Negatives (FN) | Precision | Recall | F1-Score | 95% Bootstrap CI |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **BM25-only *(Top 10 mỗi môn)*** | 50 | 29 | 21 | 96 | 58.00% | 23.20% | **33.14%** | [25.24%, 39.66%] |
| **Dense-only *(MPNet Top 10 mỗi môn)*** | 50 | 43 | 7 | 82 | 86.00% | 34.40% | **49.14%** | [40.00%, 54.87%] |
| **LLM-only *(Direct Mention Top 10)*** | 50 | 42 | 8 | 83 | 84.00% | 33.60% | **48.00%** | [37.84%, 52.46%] |
| **Base Pipeline *(Cross-Encoder thô, No-Judge)*** | 186 | 105 | 81 | 20 | 56.45% | 84.00% | **67.52%** | [60.73%, 70.35%] |
| **Hệ thống Đề xuất *(Pipeline v2)*** | **124** | **102** | **22** | **23** | **82.26%** | **81.60%** | **81.93%** | **[75.00%, 83.95%]** |
| **Mức độ Vượt trội so với Base Pipeline** | *-62 cặp* | *-3* | *-59 cặp* | *+3* | **+25.81 pp** | *-2.40 pp* | **+14.41 pp** | — |
| **Mức độ Vượt trội so với Dense-only** | *+74 cặp* | *+59* | *+15* | *-59* | *-3.74 pp* | **+47.20 pp** | **+32.79 pp** | — |

---

### 5.2. Đánh giá Mức độ Cạnh Nghiêm ngặt (Strict Canonical Edge-Level Evaluation)

Khi áp dụng tiêu chí phạt kép (bắt buộc đúng cả môn, đúng kỹ năng và trùng khớp tuyệt đối nhãn quan hệ `TEACHES` vs `SUPPORTS`):

| Hệ thống Thử nghiệm | Số cạnh Dự đoán | TP [Strict] | FP [Strict] | FN [Strict] | Precision [Strict] | Recall [Strict] | F1-Score [Strict] | 95% Bootstrap CI [Strict] |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **BM25-only** | 50 | 28 | 22 | 97 | 56.00% | 22.40% | **32.00%** | [24.56%, 38.60%] |
| **Dense-only (MPNet)** | 50 | 39 | 11 | 86 | 78.00% | 31.20% | **44.57%** | [37.25%, 51.33%] |
| **LLM-only (Direct Mention)** | 50 | 37 | 13 | 88 | 74.00% | 29.60% | **42.29%** | [34.69%, 48.70%] |
| **Base Pipeline (No-Judge)** | 186 | 97 | 89 | 28 | 52.15% | 77.60% | **62.38%** | [57.30%, 66.98%] |
| **Hệ thống Đề xuất (Pipeline v2)** | **124** | **94** | **30** | **31** | **75.81%** | **75.20%** | **75.50%** | **[70.89%, 80.24%]** |

> *Giải thích: Có 8 cạnh bắt đúng 100% kỹ năng nhưng lệch giữa TEACHES và SUPPORTS. Ở cấp độ đồ thị Neo4j, ranh giới này được lưu trữ dưới dạng thuộc tính `tier` trên cạnh, do đó F1 cốt lõi của bài toán là **81.93%**.*

---

### 5.3. Thống kê kết quả phân loại chi tiết từng học phần Benchmark

| Mã học phần | Tên học phần | Số cạnh chuẩn tắc | Phân bổ quan hệ chi tiết |
| :--- | :--- | :---: | :--- |
| **`SC6014`** | Cơ sở dữ liệu | **25** | 15 TEACHES_SKILL, 6 TEACHES_KNOWLEDGE, 4 SUPPORTS_KNOWLEDGE |
| **`IT6204`** | Công nghệ phần mềm | **29** | 13 TEACHES_SKILL, 8 TEACHES_KNOWLEDGE, 8 SUPPORTS_KNOWLEDGE |
| **`SC6206`** | Hệ quản trị CSDL | **21** | 8 TEACHES_SKILL, 7 TEACHES_KNOWLEDGE, 6 SUPPORTS_KNOWLEDGE |
| **`SC6268`** | Phát triển ứng dụng Web | **31** | 19 TEACHES_SKILL, 6 TEACHES_KNOWLEDGE, 6 SUPPORTS_KNOWLEDGE |
| **`SC6236`** | Kiến trúc doanh nghiệp & HTTT | **18** | 7 TEACHES_SKILL, 7 TEACHES_KNOWLEDGE, 4 SUPPORTS_KNOWLEDGE |
| **TỔNG CỘNG** | **5 học phần benchmark** | **124** | **62 TEACHES_SKILL, 34 TEACHES_KNOWLEDGE, 28 SUPPORTS_KNOWLEDGE** |

---

## 6. THÔNG SỐ SIÊU THAM SỐ TOÀN HỆ THỐNG (PIPELINE CONFIGURATION)

| Tầng xử lý (Layer) | Tên thành phần | Mô hình / Kỹ thuật | Cấu hình siêu tham số (Tiên nghiệm / Prior Heuristics) |
| :--- | :--- | :--- | :--- |
| **Layer 00** | Zero-shot Domain Gate | `paraphrase-multilingual-mpnet-base-v2` | $\text{Top-K} = 5$, Ngưỡng mật độ $\tau = 0.55$, Centroid 692 ESCO IT |
| **Layer 005** | Evidence Unit Builder | Segmenter đa trọng số | Trọng số: Bai (1.0), CLO Kiến thức (0.9), CLO Kỹ năng (0.85), Mục tiêu (0.6), Mô tả (0.25) |
| **Layer 01** | LLM Mention Extraction | `gemini-3.5-flash-lite` | `temperature = 0.0`, `batch_size = 15`, Async Key Rotation |
| **Layer 02** | Dense Vector Retrieval | `paraphrase-multilingual-mpnet-base-v2` | Embedding 768-d, FAISS FlatIP, `top_k = 50` |
| **Layer 02** | Sparse Lexical Retrieval | BM25 (Okapi) | `k1 = 1.5`, `b = 0.75`, `top_k = 50` |
| **Layer 03** | Rank Fusion | Reciprocal Rank Fusion (RRF) | Hằng số làm mịn $K = 60$ |
| **Layer 04** | Cross-Encoder Reranking | `nurlanm/UniSkill_Bert` | Rerank top 30, Trọng số $\alpha = 0.70$, $W_{RRF} = 0.30$ |
| **Layer 04** | Threshold Decision | Multi-tier Dynamic Threshold | Primary: $\ge 0.85$ (Skill), $\ge 0.80$ (Knowledge)<br>Secondary: $\ge 0.75$ (Skill), $\ge 0.65$ (Knowledge) |
| **Layer 05** | LLM Verification | `gemini-3.5-flash-lite` | Thẩm định chéo đối sánh đề cương, `batch_size = 3` |
| **Layer 06** | ESCO Disambiguator | Ontological Typing & Disambiguation | Ép kiểu `skill_type` RDF, khử xung đột $\text{TEACHES} \succ \text{SUPPORTS}$ |
| **Guardrails** | Bộ lọc an toàn hệ thống | Domain & Boilerplate Guards | Boilerplate ratio $\ge 0.60$, Hard cap = 35 skills / course |

---

## 7. CÁC ĐOẠN VĂN KHOA HỌC MẪU ĐƯA VÀO BÀI BÁO (READY-TO-USE PAPER SNIPPETS)

### 7.1. Tóm tắt Đề xuất (Abstract Snippet)
> **Tóm tắt.** *Việc đối chiếu chuẩn đầu ra của chương trình đào tạo (CTĐT) với yêu cầu kỹ năng của thị trường lao động thường được thực hiện thủ công, khó lặp lại và thiếu bằng chứng truy vết. Bài báo trình bày một quy trình xây dựng đồ thị tri thức cho CTĐT ngành Hệ thống thông tin, liên kết với danh mục kỹ năng và nghề nghiệp chuẩn Châu Âu (ESCO v1.2.1) trên Neo4j. Từ chuẩn đầu ra và bài học của từng học phần, mô hình ngôn ngữ lớn trích xuất các khái niệm chuyên môn; các khái niệm này được ánh xạ tới kỹ năng ESCO bằng truy xuất lai (BM25 và FAISS FlatIP, hợp nhất bằng RRF $K=60$), xếp hạng lại bằng Cross-Encoder và xác thực chéo bằng LLM Judge. Hệ thống tích hợp Cổng Mật độ Miền Zero-shot loại bỏ môn ngoài ngành tự động và Tầng Khử Mâu thuẫn Bản thể học ESCO triệt tiêu 100% cạnh xung đột đa quan hệ. Trên tập benchmark thẩm định gộp đa hệ thống (Multi-system Pooled Gold gồm 125 cạnh chuẩn tắc), phương pháp đề xuất đạt F1 ở mức liên kết kỹ năng 81.93% (Precision 82.26%, Recall 81.60%) và F1 ở mức cạnh chuẩn tắc 75.50% (Precision 75.81%, Recall 75.20%), vượt trội so với các bản cơ sở BM25 (F1 33.14%), Dense MPNet (F1 49.14%) và Base Cross-Encoder (F1 67.52%). Một lớp quy tắc Cypher hình thức cho phép phân tầng độ tin cậy của cạnh và phân tích chính xác độ phủ năng lực của CTĐT đối với 30 vị trí việc làm IT/HTTT trọng yếu.*
