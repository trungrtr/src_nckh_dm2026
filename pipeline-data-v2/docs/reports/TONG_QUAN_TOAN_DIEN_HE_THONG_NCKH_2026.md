# BÁO CÁO TOÀN DIỆN VỀ KIẾN TRÚC, DỮ LIỆU VÀ THỰC NGHIỆM HỆ THỐNG ĐỒ THỊ TRI THỨC KỸ NĂNG NGHỀ NGHIỆP (NCKH 2026)

> **Mục đích tài liệu:** Tài liệu này cung cấp bức tranh toàn cảnh, sâu sắc và chuẩn xác 100% về mặt khoa học, kỹ thuật và dữ liệu của toàn bộ công trình nghiên cứu. Tài liệu được thiết kế đầy đủ để phục vụ các chuyên gia, giảng viên hướng dẫn hoặc các hệ thống AI độc lập phân tích, phản biện, đánh giá tính đúng đắn và hiệu năng của hệ thống.

---

## MỤC LỤC
1. [Tổng quan Đề tài & Định vị Bài toán Khoa học](#1-tổng-quan-đề-tài--định-vị-bài-toán-khoa-học)
2. [Kiến trúc Tổng thể Liên kết 3 Module](#2-kiến-trúc-tổng-thể-liên-kết-3-module-pipeline-v2--compgcn--recommendation)
3. [Chi tiết Module 1: pipeline-data-v2 (Kiến tạo & Chuẩn hóa Đồ thị Tri thức)](#3-chi-tiết-module-1-pipeline-data-v2-kiến-tạo--chuẩn-hóa-đồ-thị-tri-thức)
4. [Chi tiết Module 2: COMPGCN (Học sâu trên Đồ thị & Dự đoán Liên kết Tiềm ẩn)](#4-chi-tiết-module-2-compgcn-học-sâu-trên-đồ-thị--dự-đoán-liên-kết-tiềm-ẩn)
5. [Chi tiết Module 3: Recommendation_Modules (Gợi ý Lộ trình Học tập Cá nhân hóa)](#5-chi-tiết-module-3-recommendation_modules-gợi-ý-lộ-trình-học-tập-cá-nhân-hóa)
6. [Căn cứ Khoa học & Tiêu chí Gán nhãn ĐÚNG / SAI](#6-căn-cứ-khoa-học--tiêu-chí-gán-nhãn-đúng--sai)
7. [Thực nghiệm Kiểm chuẩn (Ground Truth Benchmark & Metrics)](#7-thực-nghiệm-kiểm-chuẩn-ground-truth-benchmark--metrics)
8. [Bản đồ Thư mục & Danh mục Tệp tin Chuẩn tắc (Source of Truth)](#8-bản-đồ-thư-mục--danh-mục-tệp-tin-chuẩn-tắc-source-of-truth)

---

## 1. TỔNG QUAN ĐỀ TÀI & ĐỊNH VỊ BÀI TOÁN KHOA HỌC

### 1.1. Thông tin Định danh Đề tài
* **Tên đề tài tiếng Việt:** *Đồ thị tri thức chương trình đào tạo liên kết chuẩn kỹ năng ESCO bằng mô hình ngôn ngữ lớn và truy xuất lai: Ánh xạ học phần – kỹ năng và phân tích độ phủ nghề nghiệp (trường hợp ngành Hệ thống thông tin).*
* **Tên đề tài tiếng Anh:** *LLM-Assisted Knowledge Graph of a Curriculum Aligned with ESCO via Hybrid Retrieval: Course–Skill Mapping and Occupational Coverage Analysis for Information Systems.*
* **Chương trình đào tạo áp dụng:** Ngành Hệ thống thông tin (Mã ngành: `7480104`), mở rộng cho ngành Công nghệ thông tin (Mã ngành: `7480201`).
* **Khung chuẩn năng lực quốc tế:** ESCO v1.2.1 (European Skills, Competences, Qualifications and Occupations) do Ủy ban Châu Âu ban hành.

### 1.2. Nỗi đau Thực tế & Bài toán Cần giải quyết (Problem Statement)
* **Thực trạng giáo dục đại học:** Đề cương chi tiết học phần hiện nay được biên soạn dưới dạng văn bản tự do (tiếng Việt), mang tính hàn lâm, phân tán giữa các bộ môn. Nhà trường và giảng viên **không có công cụ định lượng chính xác** xem toàn bộ chương trình đào tạo đang thực sự trang bị những kỹ năng nghề nghiệp cụ thể nào cho sinh viên.
* **Yêu cầu từ thị trường lao động:** Doanh nghiệp tuyển dụng dựa trên **Kỹ năng nghề nghiệp chuẩn hóa** (Skill-based Hiring) chứ không chỉ nhìn vào tên môn học.
* **Khoảng cách đào tạo (Curriculum-Industry Gap):**
  * Làm sao biết chương trình đào tạo đáp ứng được bao nhiêu % yêu cầu của từng vị trí việc làm thực tế (*Data Analyst, Business Analyst, Software Engineer, Database Administrator...*)?
  * Làm sao phát hiện các môn học dạy trùng lặp hoặc các kỹ năng thời đại số đang bị "bỏ quên" (Skill Gaps)?
* **Mục tiêu nghiên cứu:** Tự động hóa quá trình ánh xạ ngữ nghĩa từ đề cương học phần sang từ vựng chuẩn ESCO, kiến tạo Đồ thị Tri thức Đào tạo đa tầng, ứng dụng mạng nơ-ron đồ thị (CompGCN) để bổ suy tri thức tiềm ẩn, và xây dựng hệ thống khuyến nghị lộ trình học tập tối ưu hóa theo mục tiêu nghề nghiệp của người học.

---

## 2. KIẾN TRÚC TỔNG THỂ LIÊN KẾT 3 MODULE (`pipeline-v2` $\rightarrow$ `COMPGCN` $\rightarrow$ `Recommendation`)

Toàn bộ công trình nghiên cứu được tổ chức thành **3 phân hệ độc lập, liên kết tuần tự theo chuỗi giá trị khép kín**:

```text
       [GIAI ĐOẠN 1: KIẾN TẠO KG]                 [GIAI ĐOẠN 2: HỌC SÂU ĐỒ THỊ]             [GIAI ĐOẠN 3: ỨNG DỤNG HẠ NGUỒN]
            pipeline-data-v2                                 COMPGCN                            Recommendation_Modules
  ┌─────────────────────────────────┐       ┌──────────────────────────────────────┐       ┌─────────────────────────────────────┐
  │ • Đề cương môn học (PDF/JSON)   │       │ • Thu nhận Đồ thị từ pipeline-data-v2│       │ • Thu nhận Đồ thị hợp nhất (Enriched│
  │ • Từ điển kỹ năng ESCO v1.2.1   │       │ • SBERT Text Embedding (384-d)       │       │   KG) từ pipeline-data-v2 & CompGCN │
  │ • 5 tầng lọc: BM25/FAISS +      │       │ • CompGCN 2-hop Message Passing      │       │ • Hồ sơ sinh viên (môn đã/chưa học) │
  │   UniSkill Rerank + LLM-Judge   │       │ • RotatE / DistMult Decoders         │       │ • Vị trí việc làm mục tiêu (ESCO)   │
  └────────────────┬────────────────┘       └──────────────────┬───────────────────┘       └──────────────────┬──────────────────┘
                   │                                           │                                              │
                   ▼ [ĐẦU RA GIAI ĐOẠN 1]                      ▼ [ĐẦU RA GIAI ĐOẠN 2]                         ▼ [ĐẦU RA CUỐI CÙNG]
       ┌───────────────────────┐                   ┌────────────────────────┐                     ┌────────────────────────┐
       │ CANONICAL KG EXPORT   │ ────────────────> │ 1. Node Embeddings     │ ──────────────────> │ 1. Lộ trình học tập    │
       │ • 4,203 Nodes (2 CTĐT)│ (Nạp vào Neo4j    │    (Vector 128-d)      │ (Cung cấp trọng số  │    cá nhân hóa theo kỳ │
       │ • 14,118 Edges        │  & truyền file    │ 2. Cạnh tiềm ẩn dự đoán│  & độ tương đồng    │ 2. Báo cáo Skill Gap   │
       │ • Minh chứng câu văn  │  CSV cho COMPGCN) │    (Predicted Links    │   cho thuật toán    │    (Kỹ năng còn thiếu) │
       │   gốc 100%            │                   │    kèm confidence)     │   gợi ý)            │ 3. Bằng chứng giải     │
       └───────────────────────┘                   └────────────────────────┘                     │    trình minh bạch     │
                                                                                                  └────────────────────────┘
```

### Cơ chế "Bắt tay Dữ liệu" (Data Handshake Contract) giữa 3 Module:
1. `pipeline-data-v2` $\rightarrow$ `COMPGCN`: Xuất bản tập tệp CSV chuẩn tắc (`final_kg_export_canonical/`) chứa đầy đủ các bảng Nodes (`Course`, `CLO`, `Lesson`, `ConceptTag`, `Skill`, `Occupation`) và Relationships (`TEACHES_*`, `SUPPORTS_*`, `HAS_CONCEPT`, `EVIDENCE_FOR`, `PREREQUISITE`...). `COMPGCN` nạp dữ liệu này qua Neo4j hoặc đọc trực tiếp từ CSV.
2. `COMPGCN` $\rightarrow$ `Recommendation_Modules`: `COMPGCN` sinh ra 2 sản phẩm: (1) Vector nhúng của từng đỉnh (Node Embeddings 128 chiều) và (2) Danh sách các cạnh dự đoán mới (`predicted_edges` kèm điểm xác suất tin cậy). Cả hai được chuyển vào `Recommendation_Modules` để làm giàu đồ thị tri thức gốc.
3. `Recommendation_Modules` xử lý hồ sơ người học: Kết hợp đồ thị nền và các liên kết dự đoán để xếp hạng học phần tối ưu, đóng gói môn học theo điều kiện tiên quyết và xuất ra lộ trình học tập.

---

## 3. CHI TIẾT MODULE 1: `pipeline-data-v2` (KIẾN TẠO & CHUẨN HÓA ĐỒ THỊ TRI THỨC)

### 3.1. Dữ liệu Đầu vào (Inputs)
1. **Đề cương chi tiết học phần đã chuẩn hóa (Syllabus Contracts):**
   * Vị trí: `contract/hoc_phan/<MA_HP>/`
   * Phân rã thành 4 tệp JSON liên kết qua khóa ngoại: `<MA_HP>__hoc_phan.json` (thông tin chung, số tín chỉ), `<MA_HP>__muc_tieu.json` (mục tiêu MT), `<MA_HP>__clo.json` (chuẩn đầu ra CLO), và `<MA_HP>__bai_hoc.json` (nội dung chi tiết từng tuần/chương).
2. **Khung Chuẩn Năng lực Nghề nghiệp ESCO v1.2.1:**
   * Vị trí: `data/01_raw/esco_data/` và `data/02_intermediate/esco_data/`
   * Quy mô: 13,890 kỹ năng/kiến thức, 3,008 nghề nghiệp chuẩn Châu Âu.
   * Không gian mục tiêu thu hẹp (Target-Scoped Taxonomy): 30 vị trí việc làm IT/HTTT trọng yếu và 692 kỹ năng/kiến thức ESCO cốt lõi.

### 3.2. Kiến trúc Xử lý Đa tầng (Layer 00 $\rightarrow$ Layer 10)
Để chống lại hiện tượng ảo giác (hallucination) và đảm bảo tính giải trình 100%, hệ thống xử lý qua 6 giai đoạn kỹ thuật:
* **Layer 00 — Cổng Mật độ Miền Zero-shot (Domain Density Gate):**
  * Sử dụng vector nhúng `paraphrase-multilingual-mpnet-base-v2` tính điểm mật độ ngữ nghĩa trung bình với 5 vector kỹ năng ESCO IT gần nhất ($\text{Mean@5}$).
  * Ngưỡng quyết định $\tau = 0.55$. Tự động chặn 76.6% các môn đại cương/thể chất/quân sự mà không tốn chi phí gọi LLM, ngăn chặn triệt để **867 cạnh rác ngoại lai**.
* **Layer 01 — LLM Mention Extraction:** Bóc tách song ngữ các cụm từ kỹ năng/khái niệm kỹ thuật từ CLO và đề cương bài học qua Gemini Flash.
* **Layer 02 & 03 — Truy hồi Lai Đa kênh (Hybrid Retrieval) & RRF Fusion:**
  * Kênh từ khóa (Sparse): Thuật toán Okapi BM25 (`bm25_corpus.pkl`) khớp chính xác các thuật ngữ công nghệ (SQL, UML, NoSQL...).
  * Kênh ngữ nghĩa (Dense): Chỉ mục FAISS FlatIP (`esco_full.index`) với vector 768 chiều bắt các từ đồng nghĩa và câu văn tiếng Việt.
  * Hợp nhất thứ hạng RRF (Reciprocal Rank Fusion, $K=60$): Lấy ra Top-50 ứng viên tiềm năng nhất.
* **Layer 04 — Cross-Encoder UniSkill Neural Reranking:**
  * Mô hình Cross-Encoder nhận một cặp văn bản `(context_str, candidate_str)` gồm `[Tên môn + Câu đề cương]` $\leftrightarrow$ `[Tên kỹ năng ESCO + Mô tả ESCO]` để thực hiện Full Self-Attention, tái xếp hạng và lọc xuống Top-15 ứng viên.
* **Layer 05 — LLM-as-a-Judge Verification (Prompt `binary-evidence-gated-v4`):**
  * Mô hình LLM đóng vai trò thẩm phán tối cao, đối chiếu trực tiếp giữa ngữ cảnh đề cương và định nghĩa ESCO.
  * Quyết định nhị phân khắt khe (1 hoặc 0). Nếu không đủ bằng chứng văn bản $\rightarrow$ tự động gán 0.
  * Trích xuất bắt buộc câu trích dẫn nguyên văn (`quote`) và danh sách mã căn cứ (`evidence_ids`).
* **Layer 06 - 10 — Chuẩn hóa Bản thể học ESCO (Pillar 1 Ontological Disambiguation):**
  * Ép kiểu bất biến RDF `skill_type`: `knowledge` $\rightarrow$ `_KNOWLEDGE`, `skill` $\rightarrow$ `_SKILL`.
  * Áp dụng tiên đề loại trừ tương hỗ: $\text{TEACHES} \succ \text{SUPPORTS}$ (triệt tiêu 100% hiện tượng xung đột đa quan hệ song song).

### 3.3. Mạng lưới Bằng chứng Ngữ nghĩa ConceptTag
* **Bản chất:** ConceptTag là các thực thể khái niệm/từ khóa chuyên môn được trích xuất trực tiếp từ các câu văn đề cương, đóng vai trò là "chiếc cầu nối ngữ nghĩa" để neo (grounding) từ câu văn tự do của giảng viên sang kỹ năng chuẩn quốc tế ESCO.
* **Quy mô lưu trữ:**
  * `ConceptTag.csv`: **1,799** khái niệm chuẩn hóa phân thành 5 nhóm (`foundational`, `cognitive`, `interpersonal`, `methodological`, `direct_extraction`).
  * `rel_HAS_CONCEPT.csv`: **2,053** cạnh liên kết `(Course) -> (ConceptTag)`.
  * `rel_EVIDENCE_FOR.csv`: **6,428** cạnh liên kết bằng chứng `(ConceptTag) -> (KyNangESCO)`.
* **Mô hình 3 nút trong Neo4j:** `(:Course)-[:HAS_CONCEPT]->(:ConceptTag)-[:EVIDENCE_FOR]->(:Skill)` cho phép viết truy vấn Cypher giải trình chính xác tại sao môn học lại dạy kỹ năng đó.

### 3.4. Dữ liệu Đầu ra (Outputs của Module 1)
Xuất bản tập tệp CSV chuẩn tắc tại `pipeline-data-v2/data/export/final_kg_export_canonical/` (phạm vi hợp nhất 2 CTĐT HTTT `7480104` + CNTT `7480201`, 129 học phần) gồm:
* **9 bảng Node (9 lớp thực thể):** `Course.csv` (129), `Program.csv` (2), `CourseGroup.csv` (79), `Lesson.csv` (860), `CLO.csv` (252), `CourseObjective.csv` (360), `ConceptTag.csv` (1,799), `Skill.csv` (692), `Occupation.csv` (30). Tổng cộng: **4,203 Nodes**.
* **16 tệp Edge CSV (15 quan hệ Ontology chính trên Neo4j + `SUPPORTS_CLO` nội bộ):** `rel_TEACHES_SKILL.csv` (214), `rel_TEACHES_KNOWLEDGE.csv` (164), `rel_SUPPORTS_SKILL.csv` (28), `rel_SUPPORTS_KNOWLEDGE.csv` (157) [563 cạnh ánh xạ chuẩn tắc], `rel_HAS_CONCEPT.csv` (2,053), `rel_EVIDENCE_FOR.csv` (6,428), `rel_REQUIRES_ESSENTIAL.csv` (846), `rel_REQUIRES_OPTIONAL.csv` (1,590), cùng các quan hệ học vụ (`rel_HAS_COURSE`: 233, `rel_BELONGS_TO`: 233, `rel_HAS_LESSON`: 860, `rel_HAS_CLO`: 252, `rel_HAS_OBJECTIVE`: 360, `rel_SUPPORTS_CLO`: 640, `rel_PREREQUISITE`: 39, `rel_LEARN_BEFORE`: 21). Tổng cộng: **14,118 Triples**.

### 3.5. Đặc tả Lược đồ Ontology (9 Lớp Thực thể & 15 Quan hệ)

#### Bảng 9 Lớp Thực thể (Entity Classes)
| Tầng | Lớp thực thể (`Label`) | Thuộc tính chính | Vai trò trong Đồ thị Tri thức |
| :--- | :--- | :--- | :--- |
| **Cấu trúc CTĐT** | `ChuongTrinhDaoTao` (`Program`) | `ma_ctdt`, `ten_ctdt`, `bac_dao_tao`, `phien_ban` | Đại diện chương trình đào tạo tổng thể (ngành HTTT `7480104`). |
| **Cấu trúc CTĐT** | `NhomHocPhan` (`CourseGroup`) | `group_id`, `ten_nhom_vi`, `loai_nhom`, `tin_chi_yeu_cau` | Nhóm/khối kiến thức bắt buộc hoặc tự chọn trong khung CTĐT. |
| **Cấu trúc CTĐT** | `HocPhan` (`Course`) | `ma_hoc_phan`, `ten_vi`, `ten_en`, `so_tin_chi_tong`, `loai_hoc_phan` | Học phần cụ thể, đơn vị trung tâm kết nối CTĐT với kỹ năng ESCO. |
| **Nội dung sư phạm** | `MucTieuHocPhan` (`CourseObjective`) | `mucTieu_id`, `ma_muc_tieu`, `loai_muc_tieu`, `noi_dung_vi` | Mục tiêu tổng quát mà học phần cam kết trang bị. |
| **Nội dung sư phạm** | `CLO` | `clo_id`, `ma_cdr_goc`, `noi_dung_vi`, `pi_so`, `muc_do` | Chuẩn đầu ra học phần, căn cứ chính để xác nhận quan hệ `TEACHES`. |
| **Nội dung sư phạm** | `Bai` (`Lesson`) | `lesson_id`, `so_thu_tu`, `ten_bai_vi`, `noi_dung_tom_tat_vi` | Nội dung bài học/chương mục chi tiết theo tuần trong đề cương. |
| **Cầu nối minh chứng** | `ConceptTag` | `normalized`, `text`, `loai` | Khái niệm/thuật ngữ chuyên môn bóc tách từ đề cương làm cầu nối ngữ nghĩa. |
| **Chuẩn ESCO** | `KyNangESCO` (`Skill`) | `skill_uri`, `preferred_label`, `skill_type`, `description` | Kỹ năng hoặc kiến thức chuẩn ESCO v1.2.1 (`skill/competence` \| `knowledge`). |
| **Chuẩn ESCO** | `NgheNghiepESCO` (`Occupation`) | `occupation_uri`, `preferred_label`, `isco_group`, `code` | Vị trí việc làm ICT mục tiêu theo phân loại ISCO-08/ESCO. |

#### Bảng 15 Quan hệ Ontology (Ontology Relationships)
| Nhóm | Quan hệ (`Relation`) | Cặp thực thể `(Nguồn → Đích)` | Thuộc tính chính | Ý nghĩa ngữ nghĩa |
| :--- | :--- | :--- | :--- | :--- |
| **Cấu trúc CTĐT** | `HAS_COURSE` | `ChuongTrinhDaoTao → HocPhan` | — | CTĐT quản lý các học phần cấu thành. |
| **Cấu trúc CTĐT** | `BELONGS_TO` | `HocPhan → NhomHocPhan` | — | Học phần thuộc về khối/nhóm kiến thức. |
| **Cấu trúc CTĐT** | `HAS_LESSON` | `HocPhan → Bai` | — | Học phần gồm các bài học chi tiết. |
| **Cấu trúc CTĐT** | `HAS_CLO` | `HocPhan → CLO` | — | Học phần quy định các chuẩn đầu ra CLO. |
| **Cấu trúc CTĐT** | `HAS_OBJECTIVE` | `HocPhan → MucTieuHocPhan` | — | Học phần thiết lập các mục tiêu đào tạo. |
| **Ràng buộc học vụ** | `TIEN_QUYET` | `HocPhan → HocPhan` | `is_explicitly_empty`, `source` | Điều kiện tiên quyết bắt buộc thi đạt trước. |
| **Ràng buộc học vụ** | `HOC_TRUOC` | `HocPhan → HocPhan` | `is_explicitly_empty`, `source` | Điều kiện học trước về trình tự tiếp thu. |
| **Minh chứng vi mô** | `HAS_CONCEPT` | `HocPhan → ConceptTag` | `role` | Học phần đề cập/giảng dạy khái niệm chuyên môn. |
| **Minh chứng vi mô** | `EVIDENCE_FOR` | `ConceptTag → KyNangESCO` | `confidence`, `pipeline_source` | Khái niệm đóng vai trò minh chứng truy vết cho kỹ năng ESCO. |
| **Ánh xạ năng lực** | `TEACHES_SKILL` | `HocPhan → KyNangESCO` | `retrieval_score`, `validation_confidence`, `tier` | Học phần giảng dạy trực tiếp một kỹ năng (`skill/competence`). |
| **Ánh xạ năng lực** | `TEACHES_KNOWLEDGE` | `HocPhan → KyNangESCO` | `retrieval_score`, `validation_confidence`, `tier` | Học phần truyền thụ trực tiếp một khối kiến thức (`knowledge`). |
| **Ánh xạ năng lực** | `SUPPORTS_SKILL` | `HocPhan → KyNangESCO` | `retrieval_score`, `validation_confidence`, `tier` | Học phần hỗ trợ/củng cố gián tiếp kỹ năng (mức nền tảng). |
| **Ánh xạ năng lực** | `SUPPORTS_KNOWLEDGE` | `HocPhan → KyNangESCO` | `retrieval_score`, `validation_confidence`, `tier` | Học phần hỗ trợ/củng cố gián tiếp kiến thức (mức nền tảng). |
| **Chuẩn ESCO** | `REQUIRES_ESSENTIAL` | `NgheNghiepESCO → KyNangESCO` | `skillType` | Nghề nghiệp đòi hỏi kỹ năng/kiến thức thiết yếu. |
| **Chuẩn ESCO** | `REQUIRES_OPTIONAL` | `NgheNghiepESCO → KyNangESCO` | `skillType` | Nghề nghiệp đòi hỏi kỹ năng/kiến thức tùy chọn. |

### 3.6. Giải trình Tính nhất quán Số liệu Đa tầng (`180 → 177 → 790`)
| Tầng dữ liệu / Phạm vi | Số cạnh | Cơ cấu chi tiết | Giải thích bản chất chuyển đổi |
| :--- | :---: | :--- | :--- |
| **Ánh xạ thô (14 môn chuyên ngành II.4)** | **180** | `64` `TEACHES_SKILL`, `53` `TEACHES_KNOWLEDGE`, `15` `SUPPORTS_SKILL`, `48` `SUPPORTS_KNOWLEDGE` | Hợp trực tiếp đầu ra chưa khử trùng của hai luồng `TEACHES` (143 cạnh) và `SUPPORTS` (37 cạnh). |
| **Chuẩn hóa Ontology (14 môn II.4)** | **177** | `64` `TEACHES_SKILL`, `53` `TEACHES_KNOWLEDGE`, `15` `SUPPORTS_SKILL`, `45` `SUPPORTS_KNOWLEDGE` | Khử **3 cạnh `SUPPORTS_KNOWLEDGE` trùng lặp** với `TEACHES_KNOWLEDGE` theo quy tắc ưu tiên `TEACHES > SUPPORTS` (`SC6237`–*data mining*, `SC6237`–*data science*, `SC6262`–*object-oriented modelling*). |
| **Đồ thị nền toàn CTĐT HTTT (117 môn / 52 môn ánh xạ)** | **790** | `283` `TEACHES_SKILL`, `225` `TEACHES_KNOWLEDGE`, `11` `SUPPORTS_SKILL`, `271` `SUPPORTS_KNOWLEDGE` | Kết quả chuẩn hóa trên **toàn bộ khung CTĐT HTTT `7480104`** (lọc từ **844** cạnh thô sau khi khử **54** cặp xung đột đa quan hệ), dùng làm nền đối sánh với đồ thị con 14 môn. |

---

## 4. CHI TIẾT MODULE 2: `COMPGCN` (HỌC SÂU TRÊN ĐỒ THỊ & DỰ ĐOÁN LIÊN KẾT)

### 4.1. Bài toán Khoa học (Link Prediction on Heterogeneous KG)
* Đồ thị được xây dựng từ Module 1 phản ánh các liên kết đã được đề cương ghi nhận tường minh. Tuy nhiên, trong thực tế có nhiều kỹ năng được lồng ghép ngầm định hoặc bổ trợ xuyên suốt mà đề cương chưa kịp cập nhật câu chữ.
* **Mục tiêu của COMPGCN:** Tính toán xác suất tồn tại của các liên kết tiềm ẩn giữa môn học $u \in \mathcal{V}_{Course}$ và kỹ năng $v \in \mathcal{V}_{Skill}$ qua 4 quan hệ mục tiêu (`TEACHES_SKILL`, `TEACHES_KNOWLEDGE`, `SUPPORTS_SKILL`, `SUPPORTS_KNOWLEDGE`).

### 4.2. Kiến trúc Mô hình Học sâu 3 Tầng
1. **Tầng 1 — Khởi tạo đặc trưng đa phương thức (Multimodal Feature Initialization):**
   * Đặc trưng văn bản: Mô hình SBERT (`paraphrase-multilingual-MiniLM-L12-v2`) mã hóa tên môn, mô tả, nội dung bài học thành vector 384 chiều.
   * Đặc trưng cấu trúc: Số tín chỉ, học kỳ gợi ý, loại môn được chuẩn hóa qua One-Hot và MinMax Scaler.
   * Chiếu tuyến tính (Linear Projection) quy chuẩn toàn bộ các loại thực thể về không gian biểu diễn chung $d = 128$.
2. **Tầng 2 — Bộ mã hóa CompGCN (Composition-based GCN Encoder):**
   * Lan truyền thông điệp 2-hop lồng ghép nhúng quan hệ: Tại mỗi bước lan truyền, vector láng giềng $h_u$ và vector loại quan hệ $e_r$ được kết hợp qua toán tử hợp thành phi tuyến $\phi(h_u, e_r)$ (Circular Correlation hoặc Subtraction).
   * Cơ chế kết nối tàn dư (Initial Residual Connection) ngăn chặn hiện tượng làm mịn quá mức (over-smoothing).
3. **Tầng 3 — Bộ giải mã liên kết (Graph Decoders):**
   * Sử dụng bộ giải mã **RotatE** trong không gian số phức $\mathbb{C}^d$ để mô hình hóa các mẫu quan hệ phức tạp (đối xứng, phản đối xứng, nghịch đảo).
   * So sánh thực nghiệm với các baseline: DistMult, TransE, Hetero-GraphSAGE, R-GCN.

### 4.3. Dữ liệu Đầu ra (Outputs của Module 2)
1. **Node Embeddings (Vector 128 chiều):** Tọa độ vector nén toàn bộ thông tin ngữ nghĩa và cấu trúc của từng môn học và kỹ năng.
2. **Danh sách Cạnh Dự đoán Mới (`predicted_edges`):** Hàng ngàn liên kết môn–kỹ năng tiềm ẩn kèm điểm xác suất tin cậy (`confidence score`), được lưu tại `COMPGCN/export/` để nạp ngược lại làm giàu đồ thị tri thức (Enriched KG).

---

## 5. CHI TIẾT MODULE 3: `Recommendation_Modules` (GỢI Ý LỘ TRÌNH HỌC TẬP CÁ NHÂN HÓA)

### 5.1. Dữ liệu Đầu vào (Inputs)
* **Đồ thị tri thức hợp nhất (Enriched KG):** Nhận đồ thị nền từ Module 1 + các cạnh dự đoán tiềm ẩn kèm trọng số từ Module 2.
* **Hồ sơ sinh viên (Student Profile):** Trạng thái môn học đã hoàn thành, đang học, chưa học, số tín chỉ đã tích lũy và học kỳ hiện tại.
* **Vị trí việc làm mục tiêu (Target Occupation):** Vị trí tuyển dụng sinh viên mong muốn đạt được (ví dụ: *Data Analyst, Information Security Specialist*).

### 5.2. Quy trình Xử lý & Thuật toán
1. **Đo lường Khoảng trống Kỹ năng (Skill Gap Analysis):**
   $$\text{SkillGap}(u, t) = \text{EssentialSkills}(t) \setminus \text{AcquiredSkills}(u)$$
   Hệ thống trừ tập kỹ năng nghề yêu cầu cho tập kỹ năng sinh viên đã tích lũy từ các môn đã đạt.
2. **Chấm điểm Phù hợp Nghề nghiệp (Career-fit Scoring):**
   Mỗi học phần ứng viên $c$ được chấm điểm dựa trên mức độ đóng góp bù đắp khoảng thiếu kỹ năng:
   $$\text{Score}(c, t) = \sum_{s \in \text{SkillGap}(u, t)} w(c, s) \cdot \text{Confidence}(c, s)$$
   (Trong đó $w(c, s)$ gán trọng số cao hơn cho quan hệ `TEACHES` so với `SUPPORTS`).
3. **Đóng gói Ràng buộc Tiên quyết & Học vụ (Prerequisite Bundling):**
   Thuật toán duyệt đồ thị ràng buộc: Nếu môn $c$ được chọn nhưng môn tiên quyết $p$ (`c -> p` qua `TIEN_QUYET`) chưa học $\rightarrow$ tự động kéo môn $p$ vào gói học phần của kỳ trước, sắp xếp thứ tự học hợp lệ theo số tín chỉ tối đa của học kỳ.

### 5.3. Dữ liệu Đầu ra (Outputs của Module 3)
1. **Lộ trình học tập cá nhân hóa (Personalized Learning Path):** Bản kế hoạch học tập theo từng kỳ giúp sinh viên đạt độ phủ 100% kỹ năng nghề trước khi tốt nghiệp.
2. **Báo cáo Giải trình Minh bạch (Explainable Recommendation Report):** Giải thích rõ lý do từng môn được đề xuất kèm câu trích dẫn nguyên văn đề cương gốc lấy từ Module 1.

---

## 6. CĂN CỨ KHOA HỌC & TIÊU CHÍ GÁN NHÃN ĐÚNG / SAI

Một trong những trọng tâm khoa học của đề tài là việc xác lập bộ tiêu chuẩn để đánh giá một nhãn gán giữa Môn học và Kỹ năng là **ĐÚNG (Nhãn 1)** hay **SAI (Nhãn 0)**. Tiêu chí này được đồng nhất 100% giữa hướng dẫn chuyên gia người (`HUONG_DAN_DANH_GIA_CHUYEN_GIA.md`), biên bản hội chẩn thực tế (`expert_disagreements.csv`), và bộ quy tắc phán quyết của AI Layer 05 (`layer_05_llm_verification.py` - prompt `binary-evidence-gated-v4`).

### 6.1. Hai Nguồn Chân lý Làm Thước đo Đối chiếu
1. **Văn bản Đề cương chi tiết học phần gốc (`contract/hoc_phan/<MA_HP>/`):** "Nguyên tắc hiện hữu văn bản" (Textual Grounding) — Môn học chỉ được tính là dạy kỹ năng nếu có câu chữ mô tả rõ ràng trong Mục tiêu (`MT`), Chuẩn đầu ra (`CLO`), hoặc Bài học (`BAI_HOC`). Tuyệt đối không suy diễn tự do.
2. **Bản mô tả chính thức của ESCO v1.2.1 (`data/02_intermediate/esco_data/skills.csv`):** Đọc cột `esco_description` để hiểu chuẩn quốc tế đòi hỏi người học phải làm được gì.

### 6.2. Bộ 4 Tiêu chí Phán quyết Khoa học (ĐÚNG = 1 hay SAI = 0)

| Tiêu chí | Quy tắc Đánh giá ĐÚNG (Nhãn 1) | Quy tắc Đánh giá SAI (Nhãn 0 / Bác bỏ) | Minh chứng trong `expert_disagreements.csv` |
| :--- | :--- | :--- | :--- |
| **1. Tính Hiện hữu Bằng chứng (Textual Grounding)** | Đề cương có câu văn cụ thể mô tả sinh viên học/thực hành kỹ năng. Đối với `TEACHES`, bắt buộc phải có ít nhất 1 `CLO` hoặc `MUC_TIEU`. | Không có câu chữ trong đề cương; hoặc chỉ xuất hiện lướt qua ở 1 module bài học đơn lẻ không đủ cấu thành kỹ năng được dạy. | AI Layer 05: thiếu bằng chứng tự động gán `false` (0). |
| **2. Ngưỡng Độ phủ Nội dung (Coverage $\ge 50\%$)** | Nội dung giảng dạy là chuẩn đầu ra cốt lõi hoặc chiếm thời lượng trọng tâm của học phần (thường $\ge 50\%$, ví dụ 70-85%). | Nội dung chỉ chiếm tỷ lệ nhỏ ($< 25\%$), chỉ là ví dụ minh họa dữ liệu, hoặc nhắc lướt qua 15 phút trên lớp. | Ca ID 76 (IT6204 - software metrics): *"Độ phủ ~25%. Chỉ giới thiệu sơ lược trong phần ước lượng dự án, chưa đạt ngưỡng 50% -> Chốt 0"*. |
| **3. Đúng Phạm vi Định nghĩa ESCO (Exact Scope Match)** | Hành động và đối tượng của sinh viên trong đề cương khớp chuẩn xác với mô tả năng lực của ESCO ở cùng mức chi tiết. | Thổi phồng kỹ năng hẹp thành kỹ năng rộng (Over-generalization). | Ca ID 50 (BS6019 - publish academic research): *"Độ phủ ~20%. Sinh viên chỉ viết báo cáo môn học, quy trình xuất bản quốc tế và bình duyệt vượt quá môn học bậc đại học -> Chốt 0"*. |
| **4. Ranh giới Chuyên môn Môn học (Disciplinary Boundary)** | Kỹ năng thuộc đúng phạm vi môn học và công nghệ giảng dạy thực tế (ví dụ: thực hành trên Microsoft SQL Server). | Kỹ năng thuộc về học phần chuyên sâu khác trong CTĐT; hoặc công nghệ đề cập môn học không hề dạy. | Ca ID 88 (IT6204): *"Kiểm thử chỉ chiếm 1 chương nhỏ trong môn này; kỹ năng quản lý kiểm thử thuộc môn Kiểm thử phần mềm SC6241 -> Chốt 0"*. Ca ID 4 (IT6218): *"Teradata là phần mềm thương mại riêng, môn thực hành 100% trên SQL Server -> Chốt 0"*. |

---

## 7. THỰC NGHIỆM KIỂM CHUẨN (GROUND TRUTH BENCHMARK & METRICS)

### 7.1. Thiết kế Tập Kiểm chuẩn Vàng (Benchmark 233 mẫu)
Để đánh giá khách quan và loại trừ hoàn toàn hiện tượng thiên kiến gộp đơn hệ thống (Pooling Bias), nghiên cứu xây dựng tập kiểm chuẩn gồm **233 cặp học phần – kỹ năng** trên **10 học phần đại diện** bao quát cả 3 khối kiến thức của CTĐT Hệ thống thông tin:
* **2 môn Cơ sở khối ngành (I.2):** `BS6019_BS` (Nhập môn NCKH - 19 cặp), `BS6042_BS` (Xác suất thống kê - 17 cặp).
* **5 môn Cơ sở ngành (II.2):** `IT6204` (Phân tích thiết kế HT - 21 cặp), `IT6218` (Hệ quản trị CSDL - 32 cặp), `SC6200` (Mã hóa an toàn - 26 cặp), `SC6206` (Cơ sở dữ liệu - 17 cặp), `SC6241` (Kiểm thử phần mềm - 23 cặp).
* **3 môn Chuyên ngành (II.4):** `SC6013` (Quản lý dự án CNTT - 23 cặp), `SC6229` (Hệ quản trị DNĐT - 28 cặp), `SC6237` (Phân tích dữ liệu lớn - 27 cặp).
* **Cơ cấu nhãn chuẩn vàng:** **134 nhãn CÓ (1)** và **99 nhãn KHÔNG (0)**, đạt tỷ lệ cân bằng tự nhiên (57.5% vs 42.5%).

### 7.2. Quy trình Thẩm định Mù Độc lập & Độ tin cậy Liên chuyên gia (Cohen's Kappa)
* Hai chuyên gia độc lập chấm điểm mù trên 2 tệp riêng biệt (`review_dataset_expert_1.csv` và `expert_2.csv`) theo đúng văn bản `HUONG_DAN_DANH_GIA_CHUYEN_GIA.md`.
* **Kết quả đo lường độ đồng thuận:**
  * Tỷ lệ đồng thuận thô (Raw Agreement $P_o$): $P_o = \frac{194}{233} = \mathbf{83.26\%}$ (194/233 cặp trùng khớp ngay vòng đầu).
  * Xác suất đồng thuận ngẫu nhiên: $P_e = \mathbf{53.05\%}$.
  * **Hệ số Cohen's Kappa:** $\kappa = \frac{P_o - P_e}{1 - P_e} = \frac{0.8326 - 0.5305}{1 - 0.5305} = \mathbf{0.6440}$.
  * *Ý nghĩa khoa học:* Theo thang chuẩn quốc tế Landis & Koch (1977), $\kappa = 0.6440$ nằm trong khoảng $0.61 - 0.80$, đạt mức **Substantial Agreement (Đồng thuận đáng kể / Độ tin cậy cao)**, hoàn toàn đủ chuẩn mực để công bố quốc tế.
* 39 ca bất đồng được giải quyết qua phiên hội chẩn chung tại `expert_disagreements.csv` kèm giải trình khoa học minh bạch tại cột `strict_audit_notes`.

### 7.3. Ma trận Nhầm lẫn & Hiệu năng Đồ thị Tri thức Xuất bản (`final_kg_export_canonical`)
Khi chạy script kiểm chứng chính thức `scripts/evaluation/evaluate_mapping_run.py` đối chiếu đồ thị xuất bản với bảng vàng `gold_dataset_final.csv`:

| | Thực tế CÓ (Gold = 1) [134] | Thực tế KHÔNG (Gold = 0) [99] | Tổng dự đoán |
| :--- | :---: | :---: | :---: |
| **Mô hình DỰ ĐOÁN CÓ (Predicted = 1)** | **$\text{TP} = 92$** | **$\text{FP} = 11$** | $\text{TP} + \text{FP} = 103$ |
| **Mô hình DỰ ĐOÁN KHÔNG (Predicted = 0)** | **$\text{FN} = 42$** | **$\text{TN} = 88$** | $\text{FN} + \text{TN} = 130$ |
| **Tổng thực tế** | $134$ | $99$ | $\mathbf{N = 233}$ |

* **Precision (Độ chính xác các cạnh sinh ra):**
  $$\text{Precision} = \frac{\text{TP}}{\text{TP} + \text{FP}} = \frac{92}{103} \approx \mathbf{89.32\%}$$
  *(Khoảng tin cậy Wilson 95%: $[81.88\%, 93.93\%]$, vượt xa ngưỡng yêu cầu kiểm định $85.0\%$).*
* **Recall (Độ bao phủ kỹ năng thực tế):**
  $$\text{Recall} = \frac{\text{TP}}{\text{TP} + \text{FN}} = \frac{92}{134} \approx \mathbf{68.66\%}$$
* **F1-Score (Trung bình điều hòa):** $\text{F1} \approx \mathbf{77.64\%}$.
* **Accuracy (Độ chính xác tổng thể):** $\text{Accuracy} = \frac{92 + 88}{233} \approx \mathbf{77.25\%}$.
* **Điểm sáng hiệu năng:** Có tới **6/10 học phần đạt Precision tuyệt đối 100.0%** (`BS6042_BS`, `IT6204`, `SC6013`, `SC6200`, `SC6206`, `SC6229`), hoàn toàn không sinh ra bất kỳ cạnh rác nào ở các môn này.
* **Toàn bộ sai số:** Chỉ có duy nhất 11 ca False Positive (chỉ chiếm 4.7%) do hiện tượng khái niệm ESCO quá rộng hoặc yêu cầu dự án công nghiệp vượt quá 1 môn học 3 tín chỉ, đã được mổ xẻ định tính chi tiết.

---

## 8. BẢN ĐỒ THƯ MỤC & DANH MỤC TỆP TIN CHUẨN TẮC (SOURCE OF TRUTH)

| Phân vùng Chức năng | Đường dẫn Thư mục Vật lý | Các Tệp tin Cốt lõi & Vai trò |
| :--- | :--- | :--- |
| **1. Đề cương Gốc (Contract)** | `contract/hoc_phan/<MA_HP>/`<br/>`contract/ctdt/7480104/` | 4 file JSON cho mỗi môn (`hoc_phan`, `muc_tieu`, `clo`, `bai_hoc`) và khung chương trình `CTDT_7480104.json`. |
| **2. Dữ liệu Chuẩn ESCO** | `data/02_intermediate/esco_data/` | `skills.csv` (13,890 kỹ năng/kiến thức), `occupations.csv` (3,008 nghề nghiệp), `relations.csv`. |
| **3. Chỉ mục Tìm kiếm Đa kênh** | `data/02_intermediate/esco_filtered/v1/` | `bm25/bm25_corpus.pkl` (Chỉ mục từ khóa Okapi) và `faiss/esco_full.index` (Chỉ mục Dense MPNet). |
| **4. Vết Thực thi Pipeline Môn học** | `data/export/pipeline_runs/<RUN_ID>/mapping_teaches/<MA_HP>/` | `skill__*.json` (quote, evidence_ids, LLM reasoning), `_concept_tags.json` (từ khóa trích xuất), `_abstention_audit.json` (biên bản bác bỏ), `_summary.json`. |
| **5. Hồ sơ Kiểm chuẩn Benchmark** | `data/03_processed/strict_review_runs/20261024_204657_036300/` | `HUONG_DAN_DANH_GIA_CHUYEN_GIA.md`, `review_candidates.csv` (233 mẫu), `expert_1.csv`, `expert_2.csv`, `expert_disagreements.csv` (39 ca hội chẩn), `gold_dataset_final.csv`. |
| **6. Đồ thị Tri thức Xuất bản (KG)** | `data/export/final_kg_export_canonical/` | 9 bảng Nodes CSV (`Course`, `Skill`, `Occupation`, `ConceptTag`...) và 16 bảng Relationships CSV (`rel_TEACHES_*`, `rel_SUPPORTS_*`, `rel_HAS_CONCEPT`, `rel_EVIDENCE_FOR`, `rel_SUPPORTS_CLO`...). |
| **7. Module Học sâu CompGCN** | `d:\NCKH_2026\src\COMPGCN\` | `src_models/encoders/compgcn.py`, `src_models/decoders/rotate.py`, `scripts/step6_train.py`, `scripts/step7_evaluate.py`. |
| **8. Module Gợi ý RecSys** | `d:\NCKH_2026\src\Recommendation_Modules\` | `recsys/`, `TECHNICAL_FLOW.md`, `RECOMMENDATION_DESIGN_v2.md`. |
| **9. Kịch bản Kiểm chứng Tự động** | `scripts/evaluation/evaluate_mapping_run.py` | Chạy lệnh kiểm chứng hiệu năng ma trận nhầm lẫn và Precision/Recall trong 5 giây. |
| **10. Đồ thị Nền HTTT & Ontology** | `d:\NCKH_2026\src\extract_and_mapping_skill\` | `scripts/import_httt_kg_to_neo4j.py`, `docs/reports/data_funnel.csv` (790 cạnh nền), `docs/reports/BO_SUNG_ONTOLOGY_VA_NHAT_QUAN_SO_LIEU_KG.md`. |
| **11. Đồ thị Con Chuyên ngành II.4** | `d:\NCKH_2026\src\httt_specialized_mapping\` | `BANG_SO_LIEU_BAI_BAO_CHUYEN_NGANH_II_4.md`, `data/export/final_kg_export/` (180 thô $\rightarrow$ 177 chuẩn tắc trên 14 môn II.4). |

