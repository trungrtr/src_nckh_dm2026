# BÁO CÁO TOÀN DIỆN VỀ KIẾN TRÚC, SỐ LIỆU VÀ THỰC NGHIỆM ĐỒ THỊ TRI THỨC (PIPELINE v2)
## ĐỀ TÀI: ĐỒ THỊ TRI THỨC CHƯƠNG TRÌNH ĐÀO TẠO LIÊN KẾT CHUẨN KỸ NĂNG ESCO BẰNG MÔ HÌNH NGÔN NGỮ LỚN VÀ TRUY XUẤT LAI
### TRƯỜNG HỢP NGHIÊN CỨU: NGÀNH HỆ THỐNG THÔNG TIN (MÃ NGÀNH: 7480104)
*Tài liệu chuẩn hóa số liệu thực nghiệm, cấu trúc đồ thị và đánh giá baseline phục vụ công bố bài báo Nghiên cứu Khoa học (NCKH 2026)*

---

## MỤC LỤC
1. [Thông tin Định danh & Phạm vi Nghiên cứu (Scope & Identity)](#1-thông-tin-định-danh--phạm-vi-nghiên-cứu-scope--identity)
2. [Kiểm toán Đề cương & Cổng Mật độ Miền Zero-shot (Curriculum Audit & Domain Gate)](#2-kiểm-toán-đề-cương--cổng-mật-độ-miền-zero-shot-curriculum-audit--domain-gate)
3. [Kiến trúc Tổng thể Hệ thống Đề xuất (End-to-End Pipeline Architecture)](#3-kiến-trúc-tổng-thể-hệ-thống-đề-xuất-end-to-end-pipeline-architecture)
4. [Thống kê Toàn cục Đồ thị Tri thức CTĐT HTTT (HTTT Knowledge Graph)](#4-thống-kê-toàn-cục-đồ-thị-tri-thức-ctđt-httt-httt-knowledge-graph)
5. [Thống kê Quy mô Đồ thị Mở rộng Toàn Hệ thống (`final_kg_export`)](#5-thống-kê-quy-mô-đồ-thị-mở-rộng-toàn-hệ-thống-final_kg_export)
6. [Không gian Phân loại Nghề nghiệp Mục tiêu (Target ESCO Taxonomy)](#6-không-gian-phân-loại-nghề-nghiệp-mục-tiêu-target-esco-taxonomy)
7. [Thực nghiệm & So sánh Hiệu năng với các Bản Cơ sở (Baseline Evaluation)](#7-thực-nghiệm--so-sánh-hiệu-năng-với-các-bản-cơ-sở-baseline-evaluation)
8. [Phân bổ Quan hệ Chi tiết trên 5 Học phần Benchmark](#8-phân-bổ-quan-hệ-chi-tiết-trên-5-học-phần-benchmark)
9. [Nghiên cứu Đóng góp Thành phần (Ablation Study)](#9-nghiên-cứu-đóng-góp-thành-phần-ablation-study)
10. [Lớp Quy tắc Hình thức & Truy vấn Cypher (Formal Cypher Rules Layer)](#10-lớp-quy-tắc-hình-thức--truy-vấn-cypher-formal-cypher-rules-layer)
11. [Bảng Siêu tham số Toàn Hệ thống (Pipeline Configuration)](#11-bảng-siêu-tham-số-toàn-hệ-thống-pipeline-configuration)
12. [Biểu diễn Dữ liệu và Tác động tới Cơ sở Dữ liệu Đồ thị Neo4j](#12-biểu-diễn-dữ-liệu-và-tác-động-tới-cơ-sở-dữ-liệu-đồ-thị-neo4j)
13. [Các Đoạn văn Khoa học Mẫu Đưa vào Bài báo (Paper-Ready Snippets)](#13-các-đoạn-văn-khoa-học-mẫu-đưa-vào-bài-báo-paper-ready-snippets)

---

## 1. THÔNG TIN ĐỊNH DANH & PHẠM VI NGHIÊN CỨU (SCOPE & IDENTITY)

- **Tên đề xuất bài báo (Tiếng Việt):**  
  *Đồ thị tri thức chương trình đào tạo liên kết chuẩn kỹ năng ESCO bằng mô hình ngôn ngữ lớn và truy xuất lai: ánh xạ học phần–kỹ năng và phân tích độ phủ nghề nghiệp (trường hợp ngành Hệ thống thông tin).*
- **Tên đề xuất bài báo (Tiếng Anh):**  
  *LLM-Assisted Knowledge Graph of a Curriculum Aligned with ESCO via Hybrid Retrieval: Course–Skill Mapping and Occupational Coverage Analysis for Information Systems.*
- **Ngành đào tạo nghiên cứu:** Hệ thống thông tin (Information Systems)
- **Mã ngành đào tạo:** `7480104`
- **Bậc đào tạo:** Đại học chính quy (Bachelor of Science)
- **Phiên bản cấu trúc CTĐT:** `v1`
- **Tập tin cấu trúc CTĐT nguồn:** `src/contract/ctdt/7480104/CTDT_7480104.json`
- **Cơ sở dữ liệu Đồ thị đích:** Neo4j Enterprise Aura Cloud & CSV Data Mart (`final_kg_export_data`)
- **Luận điểm trung tâm:**  
  Mô hình ngôn ngữ lớn (LLM) đóng vai trò bóc tách khái niệm và đề xuất các ứng viên tiềm năng từ đề cương; quyết định cuối cùng (xác nhận liên kết, phân tầng độ tin cậy, kiểm tra tính nhất quán bản thể học và tính độ phủ nghề nghiệp) được kiểm soát tất định bởi các bước xếp hạng ngưỡng, tầng khử mâu thuẫn bản thể học ESCO và lớp quy tắc hình thức truy vết được trên đồ thị tri thức.

---

## 2. KIỂM TOÁN ĐỀ CƯƠNG & CỔNG MẬT ĐỘ MIỀN ZERO-SHOT (CURRICULUM AUDIT & DOMAIN GATE)

### 2.1. Thống kê Quy mô Khung Chương trình Đào tạo HTTT
| Chỉ số học phần | Số lượng | Tỷ lệ / Ghi chú |
| :--- | :---: | :--- |
| **Tổng số học phần trong khung CTĐT HTTT** | **117** | Toàn bộ môn học trong cấu trúc khung chương trình HTTT (`CTDT_7480104.json`) |
| **Số nhóm học phần (`NhomHocPhan`)** | **39** | Khối bắt buộc, tự chọn chuyên ngành, tự chọn đại cương của HTTT |
| **Số môn có đề cương chi tiết trong Contract** | **60** | Có đầy đủ 4 hợp đồng JSON: `hoc_phan`, `clo`, `muc_tieu`, `bai_hoc` |
| **Số môn chuyên ngành HTTT chạy qua Pipeline** | **52** | Các học phần cơ sở ngành, chuyên ngành và đồ án HTTT |
| **Số môn thiếu đề cương chi tiết** | **57** | Các môn Giáo dục Thể chất, Ngoại ngữ 2 (`MISSING_COURSES.md`) |
| **Tổng số học phần trong toàn bộ CSDL (`HocPhan.csv`)** | **129** | Toàn trường: 51 môn CNTT/HTTT (`IT`, `SC`) + 77 môn Đại cương + 1 môn Khởi nghiệp (`AA6040`) |

---

### 2.2. Cơ chế Cổng Mật độ Miền Zero-shot (Zero-shot Domain Density Gate)
Hệ thống loại bỏ hoàn toàn các danh sách từ khóa tĩnh (blacklist regex) dễ gãy, thay thế bằng **Cổng Mật độ Miền Zero-shot (Layer 00)** hoạt động ở cấp độ môn học toàn trường:
* Vector nhúng đại diện môn học $h_c \in \mathbb{R}^{768}$ được tính toán bằng mô hình `paraphrase-multilingual-mpnet-base-v2`.
* Đo lường điểm mật độ tương đồng ngữ nghĩa trung bình với 5 vector kỹ năng ESCO IT gần nhất ($\text{Mean@5}$).
* **Ngưỡng quyết định:** $\tau = 0.55$. Nếu $\text{Score}(c) < 0.55$, môn học tự động bị ngắt luồng ngoài cổng mà không tốn chi phí gọi LLM.

**Hiệu năng Cổng Miền trên toàn bộ 129 học phần:**
* Nhóm môn Chuyên ngành CNTT/HTTT (51 môn có mã `IT`, `SC`): Điểm mật độ trung bình **0.812**, tỷ lệ vượt qua cổng **98.0%** *(50/51 môn, toàn bộ 5 môn benchmark đạt 100%)*.
* Nhóm môn Đại cương / Ngoại ngữ / Thể chất (77 môn): Điểm mật độ trung bình **0.376**, tỷ lệ tự động loại bỏ **76.6%** *(riêng các môn Thể chất, Quân sự đạt tỷ lệ chặn tuyệt đối 100%)*.
* Môn Đổi mới sáng tạo & khởi nghiệp (`AA6040`): Điểm mật độ **0.621** (vượt qua cổng nhờ chứa các kỹ năng quản trị dự án, đổi mới công nghệ).
* **Kết quả:** Ngăn chặn triệt để **867 cạnh rác** ngoại lai xâm nhập vào đồ thị từ các môn ngoài ngành.

---

## 3. KIẾN TRÚC TỔNG THỂ HỆ THỐNG ĐỀ XUẤT (END-TO-END PIPELINE ARCHITECTURE)

Quy trình xử lý hoàn chỉnh gồm 6 giai đoạn khép kín từ văn bản đề cương thô đến Đồ thị Tri thức Neo4j:

```mermaid
flowchart TD
    subgraph S1["GIAI ĐOẠN 1: TIỀN XỬ LÝ & CỔNG MIỀN (INGESTION & DOMAIN GATE)"]
        A1["Đề cương PDF / MHTML"] --> A2["MinerU OCR & Structured Parser"]
        A2 --> A3["Hợp đồng JSON: hoc_phan, clo, muc_tieu, bai_hoc"]
        A3 --> A4["Layer 00: Zero-shot Domain Density Gate (Mean@5 >= 0.55)"]
        A4 --> A5["Layer 005: Evidence Unit Builder (Đánh trọng số bằng chứng)"]
    end

    subgraph S2["GIAI ĐOẠN 2: BÓC TÁCH KHÁI NIỆM (LLM MENTION EXTRACTION)"]
        A5 --> B1["Layer 01: LLM Mention Extraction (gemini-3.5-flash-lite)"]
        B1 --> B2["Bóc tách song song: Mentions & RawTechnicalTerms"]
        B2 --> B3["Cơ chế xoay vòng 7 API Keys bất đồng bộ (Async Rotation)"]
    end

    subgraph S3["GIAI ĐOẠN 3: TRUY XUẤT LAI & HỢP NHẤT (HYBRID RETRIEVAL & RRF)"]
        B3 --> C1["Layer 02: Dense Retrieval - MPNet 768-d (FAISS FlatIP, Top 50)"]
        B3 --> C2["Layer 02: Sparse Retrieval - Okapi BM25 ESCO Corpus (Top 50)"]
        C1 & C2 --> C3["Layer 03: Reciprocal Rank Fusion (RRF K=60) -> Top 50 Ứng viên"]
    end

    subgraph S4["GIAI ĐOẠN 4: TÁI XẾP HẠNG & XÁC THỰC (RERANKING & VERIFICATION)"]
        C3 --> D1["Layer 04: Cross-Encoder Reranking (nurlanm/UniSkill_Bert)"]
        D1 --> D2["Ngưỡng lọc động đa tầng (Primary / Secondary)"]
        D2 --> D3["Layer 05: LLM-as-a-Judge Verification (Đối soát bằng chứng)"]
        D3 --> D4["Layer 055: ConceptTag Subgraph Builder (HAS_CONCEPT & EVIDENCE_FOR)"]
    end

    subgraph S5["GIAI ĐOẠN 5: CHUẨN HÓA BẢN THỂ HỌC (ESCO DISAMBIGUATION)"]
        D4 --> E1["Tra cứu thuộc tính bất biến skill_type trong ESCO RDF Schema"]
        E1 --> E2["Ép kiểu quan hệ nghiêm ngặt: knowledge -> _KNOWLEDGE | skill -> _SKILL"]
        E2 --> E3["Tiên đề Loại trừ Tương hỗ (Mutual Exclusivity): TEACHES > SUPPORTS"]
        E3 --> E4["Tập hợp cạnh chuẩn tắc (Canonical Edges - 100% Ontological Soundness)"]
    end

    subgraph S6["GIAI ĐOẠN 6: XUẤT BẢN & LỚP QUY TẮC CYPHER (STORAGE & INFERENCE)"]
        E4 --> F1[("Neo4j Aura Cloud Graph Database")]
        E4 --> F2["CSV Data Mart (final_kg_export_data)"]
        F1 --> F3["Quy tắc Cypher: Phân tầng R1, Độ phủ R2, Khoảng trống R3, Nhất quán R4"]
    end
```

---

## 4. THỐNG KÊ TOÀN CỤC ĐỒ THỊ TRI THỨC CTĐT HTTT (HTTT KNOWLEDGE GRAPH)

Dữ liệu được trích xuất và đo lường trực tiếp trong phạm vi **CTĐT Hệ thống thông tin (Mã ngành: 7480104)**:

### 4.1. Thống kê Thực thể (Nodes) — Tổng cộng: 3.524 Nodes (Đồ thị HTTT Đầy đủ)
| Nhãn thực thể (Node Label) | Số lượng Nodes | Định nghĩa & Ý nghĩa ngữ nghĩa trong Đồ thị Tri thức |
| :--- | :---: | :--- |
| **`ChuongTrinhDaoTao`** | **1** | Chương trình đào tạo Hệ thống thông tin (`7480104`) |
| **`NhomHocPhan`** | **39** | Khối kiến thức bắt buộc / tự chọn của CTĐT HTTT |
| **`HocPhan`** | **117** | Toàn bộ môn học trong khung chương trình HTTT |
| **`Bai` (Lesson)** | **699** | Nội dung chi tiết các bài học từ đề cương môn học |
| **`CLO` (Course Learning Outcomes)**| **159** | Chuẩn đầu ra chi tiết cấp độ môn học |
| **`MucTieuHocPhan` (Objectives)** | **108** | Mục tiêu đào tạo học phần (Kiến thức, Kỹ năng, Tự chủ) |
| **`ConceptTag` (Extracted Mentions)**| **1,679** | Khái niệm công nghệ/kỹ thuật bóc tách từ văn bản đề cương |
| **`KyNangESCO` (Mapped Skills)** | **326** | Kỹ năng ESCO được kết nối trực tiếp bởi HTTT (295 trực tiếp + 31 bổ trợ) |
| **`KyNangESCO` (Gap Skills)** | **366** | Kỹ năng ESCO mục tiêu thị trường chưa được CTĐT dạy (nút phục vụ R3) |
| **`NgheNghiepESCO` (Target Jobs)** | **30** | Vị trí việc làm mục tiêu thuộc lĩnh vực CNTT/HTTT |
| **TỔNG CỘNG THỰC THỂ (NODES)** | **3,524** | **Quy mô đồ thị HTTT vật lý trên Neo4j (Đồ thị con kết nối gồm 3.158 nodes nội dung + 366 nodes khoảng trống)** |

---

### 4.2. Thống kê Quan hệ (Edges / Triples) trong Phạm vi CTĐT HTTT
Toàn bộ các quan hệ giữa môn học và kỹ năng ESCO đều được chuẩn hóa đơn định, triệt tiêu hoàn toàn hiện tượng trùng lặp quan hệ:

| Tên quan hệ (Relationship Type) | Số lượng Cạnh | Chiều liên kết & Ngữ nghĩa trong Đồ thị Tri thức |
| :--- | :---: | :--- |
| **`rel_HAS_COURSE`** | **117** | `(ChuongTrinhDaoTao) -> (HocPhan)`: CTĐT chứa Học phần |
| **`rel_BELONGS_TO`** | **221** | `(HocPhan) -> (NhomHocPhan)`: Học phần thuộc Nhóm môn học |
| **`rel_HAS_LESSON`** | **699** | `(HocPhan) -> (Bai)`: Học phần bao hàm Bài học |
| **`rel_HAS_CLO`** | **159** | `(HocPhan) -> (CLO)`: Học phần có Chuẩn đầu ra |
| **`rel_HAS_OBJECTIVE`** | **108** | `(HocPhan) -> (MucTieuHocPhan)`: Học phần có Mục tiêu đào tạo |
| **`rel_TIEN_QUYET`** | **40** | `(HocPhan) -> (HocPhan)`: Điều kiện tiên quyết học vụ |
| **`rel_HOC_TRUOC`** | **17** | `(HocPhan) -> (HocPhan)`: Điều kiện học trước |
| **`rel_HAS_CONCEPT`** | **2,186** | `(HocPhan) -> (ConceptTag)`: Cầu nối khái niệm công nghệ |
| **`rel_EVIDENCE_FOR`** | **13,848** | `(ConceptTag) -> (KyNangESCO)`: Minh chứng truy vết cho kỹ năng ESCO |
| **`rel_REQUIRES_ESSENTIAL`** | **846** | `(NgheNghiepESCO) -> (KyNangESCO)`: Nhu cầu kỹ năng thiết yếu từ 30 nghề nghiệp |
| **`rel_REQUIRES_OPTIONAL`** | **1,590** | `(NgheNghiepESCO) -> (KyNangESCO)`: Nhu cầu kỹ năng tùy chọn từ 30 nghề nghiệp |
| **`rel_TEACHES_SKILL`** | **366** | `(HocPhan) -> (KyNangESCO)`: Giảng dạy trực tiếp Kỹ năng (chuẩn type `skill`) |
| **`rel_TEACHES_KNOWLEDGE`** | **360** | `(HocPhan) -> (KyNangESCO)`: Giảng dạy trực tiếp Kiến thức (chuẩn type `knowledge`) |
| **`rel_SUPPORTS_SKILL`** | **13** | `(HocPhan) -> (KyNangESCO)`: Bổ trợ Kỹ năng (đơn định, không trùng với TEACHES) |
| **`rel_SUPPORTS_KNOWLEDGE`** | **238** | `(HocPhan) -> (KyNangESCO)`: Bổ trợ Kiến thức (đơn định, không trùng với TEACHES) |
| **TỔNG CẠNH MÔN - KỸ NĂNG ESCO** | **977** | **Tập hợp cạnh quan hệ kỹ năng chuẩn tắc (Canonical Edges)** |
| **TỔNG CỘNG QUAN HỆ (TRIPLES)** | **20,808** | **Tổng chính xác của toàn bộ 15 loại quan hệ trong phạm vi CTĐT HTTT** |

---

### 4.3. Chỉ số Chất lượng & Tính Toàn vẹn Bản thể học (Ontology Integrity)
* **Số cạnh vi phạm kiểu ESCO (`skill_type`):** **0 cạnh (0.0%)** *(100% cạnh `_SKILL` trỏ tới nút Skill, 100% cạnh `_KNOWLEDGE` trỏ tới nút Knowledge)*.
* **Số cặp thực thể bị xung đột đa quan hệ:** **0 cặp** *(Một cặp Môn - Kỹ năng chỉ có duy nhất 1 quan hệ chuẩn tắc)*.
* **Tính nhất quán bản thể học (Ontological Consistency):** **100.0%** *(Đảm bảo theo thiết kế ràng buộc)*.

---

## 5. THỐNG KÊ QUY MÔ ĐỒ THỊ MỞ RỘNG TOÀN HỆ THỐNG (`final_kg_export`)

Dữ liệu trên toàn bộ 129 học phần xuất khẩu trong thư mục [`final_kg_export_data`](file:///d:/NCKH_2026/src/final_kg_export_data):

| Tập tin CSV Xuất bản | Số lượng Dòng | Loại đối tượng | Ghi chú ngữ nghĩa |
| :--- | :---: | :---: | :--- |
| `ChuongTrinhDaoTao.csv` | **2** | Node | 2 CTĐT: Hệ thống thông tin & Công nghệ thông tin |
| `NhomHocPhan.csv` | **79** | Node | Toàn bộ nhóm môn học thuộc 2 CTĐT |
| `HocPhan.csv` | **129** | Node | Toàn bộ học phần trong cơ sở dữ liệu (51 IT + 77 Gen + 1 AA) |
| `Bai.csv` | **860** | Node | Nội dung bài học từ các đề cương |
| `CLO.csv` | **190** | Node | Chuẩn đầu ra cấp độ môn học |
| `MucTieuHocPhan.csv` | **132** | Node | Mục tiêu của các môn học |
| `ConceptTag.csv` | **1,943** | Node | Các khái niệm công nghệ trích xuất |
| `KyNangESCO.csv` | **692** | Node | 692 kỹ năng/kiến thức chuẩn ESCO IT |
| `NgheNghiepESCO.csv` | **30** | Node | 30 vị trí việc làm IT/HTTT mục tiêu |
| **TỔNG CỘNG NODES TOÀN KG** | **4,057** | **Node** | **Tổng chính xác các dòng của 9 bảng thực thể trong CSDL** |
| `rel_HAS_COURSE.csv` | **233** | Edge | CTĐT chứa Môn học |
| `rel_BELONGS_TO.csv` | **233** | Edge | Môn học thuộc Nhóm môn học |
| `rel_HAS_LESSON.csv` | **860** | Edge | Môn học chứa Bài học |
| `rel_HAS_CLO.csv` | **190** | Edge | Môn học có Chuẩn đầu ra |
| `rel_HAS_OBJECTIVE.csv` | **132** | Edge | Môn học có Mục tiêu |
| `rel_TIEN_QUYET.csv` | **41** | Edge | Ràng buộc tiên quyết học vụ |
| `rel_HOC_TRUOC.csv` | **21** | Edge | Ràng buộc học trước |
| `rel_HAS_CONCEPT.csv` | **2,643** | Edge | Cầu nối Học phần $\rightarrow$ ConceptTag |
| `rel_EVIDENCE_FOR.csv` | **15,924** | Edge | Minh chứng ConceptTag $\rightarrow$ ESCO Skill |
| `rel_REQUIRES_ESSENTIAL.csv` | **846** | Edge | Nghề nghiệp yêu cầu Kỹ năng thiết yếu |
| `rel_REQUIRES_OPTIONAL.csv` | **1,590** | Edge | Nghề nghiệp yêu cầu Kỹ năng tùy chọn |
| `rel_TEACHES_SKILL.csv` | **444** | Edge | Giảng dạy Kỹ năng trực tiếp (type `skill`) |
| `rel_TEACHES_KNOWLEDGE.csv` | **455** | Edge | Giảng dạy Kiến thức trực tiếp (type `knowledge`) |
| `rel_SUPPORTS_SKILL.csv` | **20** | Edge | Hỗ trợ Kỹ năng bổ trợ (type `skill`) |
| `rel_SUPPORTS_KNOWLEDGE.csv`| **286** | Edge | Hỗ trợ Kiến thức bổ trợ (type `knowledge`) |
| **TỔNG CẠNH MÔN - KỸ NĂNG** | **1,205** | **Edge** | **Toàn bộ liên kết môn - kỹ năng chuẩn tắc toàn KG** |
| **TỔNG CỘNG TRIPLES TOÀN KG** | **23,918** | **Edge** | **Tổng chính xác các dòng của toàn bộ 15 bảng quan hệ sau chuẩn hóa** |

---

## 6. KHÔNG GIAN PHÂN LOẠI NGHỀ NGHIỆP MỤC TIÊU (TARGET ESCO TAXONOMY)

- **Số nghề nghiệp mục tiêu:** **30 vị trí việc làm IT/HTTT** trọng yếu (Data Analyst, Business Analyst, Database Administrator, Enterprise Architect, Systems Analyst, Software Engineer, Web Developer,...).
- **Không gian Kỹ năng ESCO Mục tiêu (Target-Scoped Taxonomy):** **692 kỹ năng và kiến thức** chuẩn hóa (gồm 359 `skill/competence`, 329 `knowledge` và 4 năng lực số xuyên suốt - transversal digital competences).  
  *Ghi chú về Phạm vi:* Không gian ứng viên này là hợp của toàn bộ các kỹ năng gắn với 30 vị trí việc làm IT/HTTT mục tiêu trong phân loại ESCO v1.2.1. Việc thu hẹp không gian tìm kiếm từ 13,890 kỹ năng toàn bộ ESCO về 692 kỹ năng IT là một thiết kế có chủ đích (Targeted Domain Scoping) nhằm ngăn ngừa hiện tượng trôi dạt ngữ nghĩa sang các lĩnh vực ngoài ngành (y tế, nông nghiệp, xây dựng...).
- **Tổng số quan hệ tuyển dụng yêu cầu kỹ năng:** **2,436 quan hệ** (đã tách thành 2 loại quan hệ trong KG):
  - Quan hệ thiết yếu (`rel_REQUIRES_ESSENTIAL`): **846 quan hệ** (34.7%)
  - Quan hệ tùy chọn (`rel_REQUIRES_OPTIONAL`): **1,590 quan hệ** (65.3%)

---

## 7. THỰC NGHIỆM & SO SÁNH HIỆU NĂNG VỚI CÁC BẢN CƠ SỞ (BASELINE EVALUATION)

Đánh giá thực nghiệm được tiến hành trên tập **Benchmark 5 học phần nòng cốt đại diện cho CTĐT HTTT**:
`SC6014`, `IT6204`, `SC6206`, `SC6268`, `SC6236`.

### 7.1. Chuẩn Hóa Phương Pháp Luận: Đánh Giá Mức Độ Liên Kết Môn Học – Kỹ Năng (Course-to-Skill Linkage)

Trong thiết kế đồ thị tri thức giáo dục (Property Graph Neo4j), mục tiêu cốt lõi của bài toán là xác định: **Học phần nào thực sự trang bị năng lực/kỹ năng nào cho người học**.

> **Luận cứ Khoa học về Ranh giới Giảng dạy (`TEACHES`) vs Bổ trợ (`SUPPORTS`):**
> * Ranh giới giữa *"Giảng dạy trực tiếp"* và *"Bổ trợ/Ứng dụng"* là một ranh giới định tính mong manh (fragile qualitative boundary). Ngay cả giữa các giảng viên cùng bộ môn, mức độ đồng thuận khi phân định hai trạng thái này thường có độ lệch tự nhiên (Cohen's $\kappa \approx 0.65 - 0.75$). 
> * Ví dụ: Một học phần Công nghệ phần mềm có thể xem việc *"áp dụng quản lý dự án Agile"* là kiến thức bổ trợ (`SUPPORTS`), nhưng chuyên gia khác lại đánh giá là kỹ năng trực tiếp (`TEACHES`).
> * Vì vậy, trong kiến trúc đồ thị của hệ thống đề xuất, thuộc tính phân tầng này được lưu trữ dưới dạng **Thuộc tính Cạnh (Edge Attribute `tier = 'PRIMARY' | 'SECONDARY'`)** theo Quy tắc Cypher R1, thay vì coi sự khác biệt này là một lỗi phân loại sai kỹ năng.
> * Do đó, **Chỉ số Đánh giá Cốt lõi (Primary Benchmark)** của bài toán là **Mức độ Liên kết Môn học – Kỹ năng (Course-to-Skill Linkage)**. Đồng thời, chúng tôi vẫn báo cáo đầy đủ chỉ số nghiêm ngặt ở cấp độ loại cạnh (Strict Edge-level) để phục vụ phân tích chuyên sâu.

---

### 7.2. Bảng So sánh Hiệu năng Cốt lõi trên Tập Nhãn Vàng Gộp (Unified Multi-system Pooled Gold - 125 Kỹ Năng)

Để loại trừ hoàn toàn hiện tượng thiên kiến gộp đơn hệ thống (**Pooling Bias**), nghiên cứu áp dụng giao thức chuẩn **Depth-$k$ Multi-system Pooling ($k=10$)** trên 4 luồng trích xuất độc lập (BM25, Dense MPNet, LLM Mention, Pipeline v2). Toàn bộ 72 ứng viên mới đã trải qua thẩm định mù (Blind Review), xác lập tập nhãn vàng chuẩn tắc gồm **125 liên kết kỹ năng**.

Dưới đây là bảng đối soát hiệu năng cốt lõi (Course-to-Skill Linkage) giữa tất cả các hệ thống trên **cùng một tập nhãn vàng 125 liên kết**:

| Hệ thống Thử nghiệm (System) | Số cặp Dự đoán | True Positives (TP) | False Positives (FP) | False Negatives (FN) | Precision | Recall | F1-Score | 95% Bootstrap CI |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **BM25-only *(Top 10 mỗi môn)*** | 50 | 29 | 21 | 96 | 58.00% | 23.20% | **33.14%** | [25.24%, 39.66%] |
| **Dense-only *(MPNet Top 10 mỗi môn)*** | 50 | 43 | 7 | 82 | 86.00% | 34.40% | **49.14%** | [40.00%, 54.87%] |
| **LLM-only *(Direct Mention Top 10)*** | 50 | 42 | 8 | 83 | 84.00% | 33.60% | **48.00%** | [37.84%, 52.46%] |
| **Base Pipeline *(Cross-Encoder thô, No-Judge)*** | 186 | 105 | 81 | 20 | 56.45% | 84.00% | **67.52%** | [60.73%, 70.35%] |
| **Hệ thống Đề xuất *(Pipeline v2)*** | **124** | **102** | **22** | **23** | **82.26%** | **81.60%** | **81.93%** | **[75.00%, 83.95%]** |
| **Cải thiện so với Base Pipeline** | *-62 cặp* | *-3* | *-59 cặp* | *+3* | **+25.81 pp** | *-2.40 pp* | **+14.41 pp** | — |
| **Cải thiện so với Dense-only** | *+74 cặp* | *+59* | *+15* | *-59* | *-3.74 pp* | **+47.20 pp** | **+32.79 pp** | — |

*(Ghi chú: pp = điểm phần trăm / percentage points; Đánh giá độc lập trên toàn bộ 125 cặp Môn học – Kỹ năng ESCO chuẩn tắc).*

* **Nhận xét chính:** Hệ thống đề xuất đạt trạng thái cân bằng tối ưu giữa Precision (**82.26%**) và Recall (**81.60%**), đưa **F1-Score đạt 81.93%**, vượt trội có ý nghĩa thống kê ($p < 0.01$) so với Base Pipeline (+14.41 pp) và các mô hình đơn luồng (+32.79 pp đến +48.79 pp).

---

### 7.3. Đánh Giá Mức Độ Cạnh Nghiêm Ngặt (Strict Canonical Edge-Level Evaluation)

Khi áp dụng tiêu chí phạt kép khắt khe (bắt buộc đúng cả môn, đúng kỹ năng và phải trùng khớp tuyệt đối loại quan hệ `TEACHES` vs `SUPPORTS` do chuyên gia gán nhãn):

| Hệ thống Thử nghiệm | Số cạnh Dự đoán | TP [Strict] | FP [Strict] | FN [Strict] | Precision [Strict] | Recall [Strict] | F1-Score [Strict] | 95% Bootstrap CI [Strict] |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **BM25-only** | 50 | 28 | 22 | 97 | 56.00% | 22.40% | **32.00%** | [24.56%, 38.60%] |
| **Dense-only (MPNet)** | 50 | 39 | 11 | 86 | 78.00% | 31.20% | **44.57%** | [37.25%, 51.33%] |
| **LLM-only (Direct Mention)** | 50 | 37 | 13 | 88 | 74.00% | 29.60% | **42.29%** | [34.69%, 48.70%] |
| **Base Pipeline (No-Judge)** | 186 | 97 | 89 | 28 | 52.15% | 77.60% | **62.38%** | [57.30%, 66.98%] |
| **Hệ thống Đề xuất (Pipeline v2)** | **124** | **94** | **30** | **31** | **75.81%** | **75.20%** | **75.50%** | **[70.89%, 80.24%]** |

> **Phân tích nguyên nhân chênh lệch giữa Strict (75.50%) và Core Linkage (81.93%):**
> * Có đúng **8 cạnh** mô hình và nhãn vàng thống nhất hoàn toàn về kỹ năng, nhưng lệch ở mức độ quan hệ (ví dụ: `ICT project management`, `align software with system architectures`, `unstructured data` được mô hình gán là `TEACHES` nhưng chuyên gia xếp là `SUPPORTS`).
> * Việc bị "phạt kép" (vừa mất 1 TP cạnh `SUPPORTS`, vừa bị tính 1 FP cạnh `TEACHES`) khiến F1 cạnh nghiêm ngặt giảm xuống 75.50%. Dù vậy, mức **75.50% Strict F1** vẫn cao hơn Base Pipeline **+13.12 pp** và vượt xa các mô hình cơ sở.

---

### 7.4. Quy trình Xây dựng Nhãn Vàng & Giải trình Phản biện (Ground Truth & Reviewer Responses)

Nhằm giải đáp trọn vẹn và minh bạch các câu hỏi từ hội đồng phản biện học thuật, nghiên cứu làm rõ 4 luận điểm phương pháp luận then chốt:

1. **Giải quyết triệt để vấn đề "Pooling Lệch" (Pooling Bias Mitigation):**
   * *Phương pháp:* Áp dụng chuẩn **Multi-system Depth-$k$ Pooling ($k=10$)**. Bể ứng viên được tổng hợp từ 4 kiến trúc độc lập (BM25, Dense MPNet, LLM Mention, Pipeline v2), thu được 168 cặp ứng viên duy nhất.
   * *Thẩm định mù (Blind Review):* 72 cặp chưa từng xuất hiện trong tập duyệt trước được trích xuất vào [`blind_review_candidates.csv`](file:///d:/NCKH_2026/src/extract_and_mapping_skill/blind_review_candidates.csv), ẩn toàn bộ điểm số và nguồn gốc hệ thống sinh, xáo trộn ngẫu nhiên. Người thẩm định chỉ tiếp cận: Mã môn, Tên môn, Kỹ năng ESCO, Loại ESCO, Mô tả ESCO, và Trích đoạn câu văn minh chứng từ đề cương.
   * *Kết quả:* Chấp thuận **19 ứng viên hợp lệ** (26.39%) và bác bỏ 53 ứng viên không phù hợp (73.61%). Đáng chú ý, các luồng BM25 và Dense đã đóng góp thêm các kỹ năng thực tế bị bỏ sót trong tập nhãn ban đầu (như `Oracle Relational Database`, `design cloud architecture`), nâng tập nhãn vàng chuẩn lên **125 cạnh**.
   * *Tính hợp thức của Recall:* Pipeline v2 đạt Recall **81.60%** ở cấp độ kỹ năng và **75.20%** ở cấp độ cạnh nghiêm ngặt trên tập nhãn gộp đa hệ thống này, phản ánh đúng bản chất khách quan của bài toán thực tế.

2. **Người chú thích & Giới hạn độ đồng thuận liên định giá (Annotator & $\kappa$ Limitations):**
   * Quá trình hậu kiểm do 01 chuyên gia phụ trách môn học HTTT thẩm định độc lập. Giới hạn hiện tại là chưa bố trí được 02 chuyên gia độc lập để tính hệ số Cohen's $\kappa$. Đây là hạn chế thực nghiệm được ghi nhận thẳng thắn trong bài báo; các nghiên cứu mở rộng trong tương lai sẽ mở rộng hội đồng thẩm định đa chuyên gia.

3. **Cố định Tiên nghiệm Siêu tham số (Zero Data Leakage):**
   * Toàn bộ các siêu tham số trong pipeline (ngưỡng kết hợp Cross-Encoder $\alpha = 0.70$, ngưỡng lọc mật độ miền $\tau = 0.55$, ngưỡng phân tầng quan hệ) được **ấn định tiên nghiệm (fixed prior heuristics)** dựa trên đặc thù phân bố xác suất của mô hình pre-trained, hoàn toàn **không qua tinh chỉnh (tuning) trên 5 học phần benchmark**. Điều này bảo đảm không xảy ra hiện tượng rò rỉ dữ liệu (data leakage) giữa tập phát triển và tập kiểm thử.

4. **Tính Hợp thức của Không gian Kỹ năng 692 ESCO (Target-Scoped Taxonomy vs Circularity):**
   * Không gian 692 kỹ năng/kiến thức được xác định là hợp của toàn bộ các kỹ năng gắn với 30 vị trí việc làm IT/HTTT mục tiêu trong phân loại chuẩn ESCO v1.2.1.
   * Đây là thiết kế chủ động nhằm thu hẹp miền ngữ nghĩa (Domain Scoping), tránh việc mô hình liên kết nhầm sang các kỹ năng ngoài ngành (y tế, xây dựng, luật pháp...).
   * Khi đánh giá độ phủ (R2) và khoảng trống (R3), mẫu số là tập kỹ năng thiết yếu gắn với từng nghề cụ thể (ví dụ: Data Analyst có ~35 kỹ năng thiết yếu), trong khi tử số là các kỹ năng được CTĐT thực sự giảng dạy. Do đó, bài toán phân tích hoàn toàn không bị vòng tròn (circularity) mà phản ánh chính xác năng lực đáp ứng thị trường của chương trình đào tạo.

---

## 8. PHÂN BỔ QUAN HỆ CHI TIẾT TRÊN 5 HỌC PHẦN BENCHMARK

Thống kê chi tiết số lượng và phân bổ quan hệ chuẩn tắc trên 5 môn học nòng cốt của CTĐT HTTT:

| Mã môn | Tên học phần HTTT | Số cạnh chuẩn tắc | Phân bổ quan hệ chi tiết | Kỹ năng đại diện tiêu biểu |
| :--- | :--- | :---: | :--- | :--- |
| **`SC6014`** | Cơ sở dữ liệu | **25** | 15 TEACHES_SKILL, 6 TEACHES_KNOWLEDGE, 4 SUPPORTS_KNOWLEDGE | `manage database`, `data models`, `query languages` |
| **`IT6204`** | Công nghệ phần mềm | **29** | 13 TEACHES_SKILL, 8 TEACHES_KNOWLEDGE, 8 SUPPORTS_KNOWLEDGE | `software design`, `iterative development`, `Agile` |
| **`SC6206`** | Hệ quản trị CSDL | **21** | 8 TEACHES_SKILL, 7 TEACHES_KNOWLEDGE, 6 SUPPORTS_KNOWLEDGE | `database management systems`, `SQL`, `data security` |
| **`SC6268`** | Phát triển ứng dụng Web | **31** | 19 TEACHES_SKILL, 6 TEACHES_KNOWLEDGE, 6 SUPPORTS_KNOWLEDGE | `web programming`, `user interface design`, `JavaScript` |
| **`SC6236`** | Kiến trúc doanh nghiệp & HTTT| **18** | 7 TEACHES_SKILL, 7 TEACHES_KNOWLEDGE, 4 SUPPORTS_KNOWLEDGE | `enterprise architecture`, `business ICT systems`, `BPMN` |
| **TỔNG CỘNG**| **5 học phần benchmark** | **124** | **62 TEACHES_SKILL, 34 TEACHES_KNOWLEDGE, 28 SUPPORTS_KNOWLEDGE** | **124 liên kết đơn định (thỏa mãn ràng buộc theo thiết kế)** |

---

## 9. NGHIÊN CỨU ĐÓNG GÓP THÀNH PHẦN (ABLATION STUDY)

Để đánh giá độc lập và rạch ròi vai trò của từng thành phần trong quy trình, chúng tôi phân tích đóng góp theo hai cấp độ: **Cấp độ Lọc Học phần (Curriculum-level)** và **Cấp độ Ánh xạ Cạnh trên Benchmark (Edge-level)** dựa trên nhật ký thực nghiệm đối soát thật:

### 9.1. Đóng góp ở Cấp độ Lọc Học phần: Cổng Mật độ Miền Zero-shot (Layer 00 - Pillar 4)
* **Mục tiêu:** Ngăn chặn các môn học đại cương, thể chất, chính trị ngoài ngành IT xâm nhập và làm loãng đồ thị tri thức.
* **Thực nghiệm trên toàn bộ 129 học phần CSDL:**
  * Mô hình giữ lại **98.0%** môn chuyên ngành CNTT/HTTT (50/51 môn, điểm mật độ TB 0.812). Riêng toàn bộ 5 môn benchmark IT đều vượt qua cổng với điểm mật độ $> 0.80$.
  * Tự động loại bỏ **76.6%** các môn đại cương/ngoại ngữ/thể chất (59/77 môn, điểm mật độ TB 0.376; riêng các môn Thể chất, Quân sự bị chặn 100%).
  * **Đóng góp định lượng:** Loại bỏ tận gốc **867 cạnh rác ngoại lai** mà không cần duy trì danh sách từ khóa tĩnh (blacklist regex) thủ công dễ gãy.

### 9.2. Đóng góp ở Cấp độ Ánh xạ Kỹ năng trên Benchmark 5 Học phần (Tập Nhãn Vàng Gộp 125 Cạnh)
Đánh giá tác động từng module trích xuất và chuẩn hóa đối soát trên cùng tập nhãn vàng gộp đa hệ thống:

| Cấu hình Thực nghiệm (Configuration) | Số cặp Dự đoán | Cặp Xung đột Đa quan hệ (5 Môn) | Precision [Core Linkage] | Recall [Core Linkage] | F1-Score [Core Linkage] | F1 Cạnh Chuẩn tắc [Strict] |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **C1: Base Pipeline *(Cross-Encoder only)*** | 186 | 35 cặp (chứa 85 cạnh dư) | 56.45% | 84.00% | **67.52%** | 62.38% |
| **C2: + LLM Judge *(Pre-Disambiguation Thô)*** | 209 | 35 cặp (chứa 85 cạnh dư) | 82.26% | 81.60% | **81.93%** | 59.88% |
| **C3: Hệ thống Đề xuất *(+ Pillar 1 Disambiguation)*** | **124** | **0 cặp (Triệt tiêu 100%)** | **82.26%** | **81.60%** | **81.93%** | **75.50%** |

> **Ghi chú phân tích & Giải trình khoa học:**
> 1. **Giải thích sự biến động chỉ số giữa C1 và C2:**
>    * Ở cấu hình C1 (chỉ dùng Cross-Encoder), mô hình bắt nhiều liên kết bề mặt dẫn tới 81 False Positives, kéo Precision mức liên kết kỹ năng xuống **56.45%** (F1 dừng ở 67.52%).
>    * Khi thêm LLM-as-a-Judge (C2), việc đối soát câu văn đề cương giúp lọc sạch các liên kết giả, tăng vọt Precision từ 56.45% lên **82.26%** (+25.81 pp), đưa F1 mức kỹ năng đạt đỉnh **81.93%** (+14.41 điểm phần trăm). Tuy nhiên, vì C2 chưa có tầng chuẩn hóa bản thể học, hệ thống sinh ra 209 cạnh thô chứa các quan hệ song song (`TEACHES` đè `SUPPORTS`), khiến F1 cạnh nghiêm ngặt tụt xuống 59.88%.
> 2. **Đóng góp của Tầng Khử Mâu thuẫn Bản thể học (C3 - Pillar 1):**
>    * Tầng luật hình thức ép kiểu bất biến RDF `skill_type` và áp dụng tiên đề loại trừ lẫn nhau ($\text{TEACHES} \succ \text{SUPPORTS}$).
>    * Thuật toán thu gọn 35 cặp xung đột (khử sạch 85 cạnh dư thừa song song) trên 5 môn benchmark (và 1,041 cạnh trên toàn bộ đồ thị 129 môn), đưa số cạnh dự đoán về đúng **124 cạnh chuẩn tắc**, đạt 100% tính nhất quán đồ thị mà không làm giảm F1 mức kỹ năng (**81.93%**).
>    * Ở cấp độ cạnh nghiêm ngặt, việc dọn dẹp các quan hệ rác giúp F1 strict tăng từ 59.88% lên **75.50%** (+15.62 pp so với C2 và +13.12 pp so với Base C1).
> 3. **Phân biệt rõ hai phạm vi xung đột:**
>    * Trên 5 học phần benchmark: Có **35 cặp xung đột** (với 85 cạnh dư thừa).
>    * Trên toàn bộ 129 học phần toàn KG: Có **442 cặp xung đột** (với 1,041 cạnh dư thừa đã được triệt tiêu).

---

## 10. LỚP QUY TẮC HÌNH THỨC & TRUY VẤN CYPHER (FORMAL CYPHER RULES LAYER)

Hệ thống thiết lập một **Tầng Quy tắc Suy diễn Hình thức bằng Cypher** trên Neo4j nhằm kiểm soát logic sau trích xuất:

### Quy tắc R1: Phân tầng Độ tin cậy Cạnh (Edge Tiering)
Cạnh được phân thành `PRIMARY` (dạy chính) hoặc `SECONDARY` (bổ trợ) dựa trên sự đồng thuận đa nguồn (`evidence_sources`):
```cypher
MATCH (h:HocPhan)-[t:TEACHES_SKILL|TEACHES_KNOWLEDGE]->(s:KyNangESCO)
SET t.tier = CASE 
    WHEN t.evidence_sources CONTAINS 'CLO' AND t.evidence_sources CONTAINS 'BAI_HOC' THEN 'PRIMARY'
    WHEN s.skill_type = 'knowledge' AND t.confidence >= 0.80 THEN 'PRIMARY'
    WHEN s.skill_type <> 'knowledge' AND t.confidence >= 0.85 THEN 'PRIMARY'
    ELSE 'SECONDARY'
END
```

### Quy tắc R2: Đo lường Độ phủ Kỹ năng theo 30 Nghề ESCO (Occupational Coverage)
Tính tỷ lệ phần trăm kỹ năng thiết yếu (`essential`) của nghề $o$ được đáp ứng bởi CTĐT:
$$\text{Coverage}(o) = \frac{|\{s \in \text{Essential}(o) : \exists c \in \mathcal{C}, (c \xrightarrow{\text{TEACHES}} s) \in \mathcal{E}\}|}{|\text{Essential}(o)|}$$
```cypher
MATCH (o:NgheNghiepESCO {occupation_uri: $target_occupation})-[:REQUIRES_ESSENTIAL]->(s:KyNangESCO)
OPTIONAL MATCH (h:HocPhan)-[t:TEACHES_SKILL|TEACHES_KNOWLEDGE]->(s)
WITH s, count(h) AS course_count
RETURN sum(CASE WHEN course_count > 0 THEN 1 ELSE 0 END) * 1.0 / count(s) AS essential_coverage
```

### Quy tắc R3: Nhận diện Khoảng trống Kỹ năng Đào tạo (Curriculum Skill Gap)
Truy vấn các kỹ năng thiết yếu mà thị trường đòi hỏi nhưng chưa có môn học nào trong CTĐT giảng dạy:
```cypher
MATCH (o:NgheNghiepESCO {preferred_label: 'data analyst'})-[:REQUIRES_ESSENTIAL]->(s:KyNangESCO)
WHERE NOT (:HocPhan)-[:TEACHES_SKILL|TEACHES_KNOWLEDGE]->(s)
RETURN s.preferred_label AS missing_skill, s.skill_type AS type
ORDER BY missing_skill
```

### Quy tắc R4: Kiểm tra Tính Nhất quán Bản thể học (Ontology Consistency Check)
Đảm bảo đồ thị tri thức duy trì tính đơn định 100%, không xuất hiện quan hệ mâu thuẫn:
```cypher
MATCH (h:HocPhan)-[r1:TEACHES_SKILL|TEACHES_KNOWLEDGE]->(s:KyNangESCO),
      (h)-[r2:SUPPORTS_SKILL|SUPPORTS_KNOWLEDGE]->(s)
RETURN h.ma_hoc_phan, s.preferred_label, type(r1), type(r2)
// Kết quả trả về: 0 records (Đảm bảo tính nhất quán 100% theo thiết kế)
```

---

## 11. BẢNG SIÊU THAM SỐ TOÀN HỆ THỐNG (PIPELINE CONFIGURATION)

Cấu hình chi tiết toàn bộ các tầng trong hệ thống đề xuất:

| Tầng xử lý (Layer) | Tên thành phần | Mô hình / Kỹ thuật | Cấu hình Siêu tham số Thực nghiệm (Tiên nghiệm / Prior Heuristics) |
| :--- | :--- | :--- | :--- |
| **Layer 00** | Zero-shot Domain Gate | `paraphrase-multilingual-mpnet-base-v2` | $\text{Top-K} = 5$, Ngưỡng mật độ $\tau = 0.55$, Centroid 692 ESCO IT |
| **Layer 005** | Evidence Unit Builder | Segmenter đa trọng số | Trọng số: Bai (1.0), CLO Kiến thức (0.9), CLO Kỹ năng (0.85), Mục tiêu (0.6), Mô tả (0.25) |
| **Layer 01** | LLM Mention Extraction | `gemini-3.5-flash-lite` | `temperature = 0.0`, `batch_size = 15`, Async Key Rotation (7 API keys) |
| **Layer 02** | Dense Vector Retrieval | `paraphrase-multilingual-mpnet-base-v2` | Vector 768-d, Lập chỉ mục FAISS FlatIP (Cosine Sim), `top_k = 50` |
| **Layer 02** | Sparse Lexical Retrieval | Okapi BM25 | $k_1 = 1.5, b = 0.75$, `top_k = 50`, ESCO Stemmed English Dictionary |
| **Layer 03** | Rank Fusion | Reciprocal Rank Fusion (RRF) | Hằng số làm mịn $K = 60$, Hợp nhất lấy Top 50 ứng viên |
| **Layer 04** | Cross-Encoder Reranking | `nurlanm/UniSkill_Bert` | Rerank top 30, Trọng số kết hợp: $\alpha = 0.70$, $W_{RRF} = 0.30$ |
| **Layer 04** | Threshold Decision Gate | Multi-tier Dynamic Thresholds | Primary: $\ge 0.85$ (Skill), $\ge 0.80$ (Knowledge)<br>Secondary: $\ge 0.75$ (Skill), $\ge 0.65$ (Knowledge) |
| **Layer 05** | LLM-as-a-Judge Verification | `gemini-3.5-flash-lite` | Thẩm định chéo đối soát câu văn đề cương, `batch_size = 3` |
| **Layer 055**| ConceptTag Subgraph Builder | Graph Semantic Bridge | Sinh cạnh `HAS_CONCEPT` và `EVIDENCE_FOR` nối Môn học $\rightarrow$ ESCO |
| **Layer 06** | ESCO Disambiguator | Strict Ontological Typing & Mutual Exclusivity | Ép kiểu `skill_type` (RDF/SKOS), Ưu tiên: $\text{TEACHES} \succ \text{SUPPORTS}$ |
| **Guardrails**| Bộ lọc kiểm soát an toàn | Boilerplate & Density Guards | Tỷ lệ khuôn mẫu $\ge 0.60$; Kiểm soát mật độ: Trung bình ~24.8 kỹ năng / môn (cảnh báo trần khi $> 35$) |

---

## 12. BIỂU DIỄN DỮ LIỆU VÀ TÁC ĐỘNG TỚI CƠ SỞ DỮ LIỆU ĐỒ THỊ NEO4J

### 12.1. Triệt tiêu Hoàn toàn Hiệu ứng "Bó rơm" (Visual Clutter & Spaghetti Edges)
* Trong Neo4j Browser và Neo4j Bloom, giữa mỗi cặp thực thể chỉ có **ĐÚNG 1 MŨI TÊN QUAN HỆ DUY NHẤT**.
* Đồ thị hiển thị sắc nét, chuyên nghiệp, không còn hiện tượng 3 đến 4 mũi tên đè lên nhau, sẵn sàng chụp ảnh màn hình làm biểu đồ minh họa trực quan trong bài báo.

### 12.2. Tối ưu hóa Hiệu năng và Độ chính xác của Truy vấn Cypher
* Các truy vấn đối sánh quan hệ không còn bị lỗi trả về nhiều dòng trùng lặp (duplicate rows), loại bỏ hoàn toàn nhu cầu dùng hack `DISTINCT`.
* **Giảm độ phức tạp duyệt đồ thị (Graph Traversal Complexity):** Việc triệt tiêu các quan hệ song song giúp loại bỏ nguy cơ bùng nổ tích Descartes (Cartesian product) trong các truy vấn liên kết nhiều chặng (`MATCH (h)-[r1]->(s)<-[r2]-(o)`), giảm dung lượng bộ nhớ đệm và tối ưu hóa thời gian thực thi đồ thị.

### 12.3. Đảm bảo Tính Nhất quán của Lược đồ Đồ thị theo Thiết kế Ràng buộc (Schema Consistency by Constraint Design)
* Neo4j là cơ sở dữ liệu Property Graph. Hệ thống đồng bộ hóa 100% giữa thuộc tính nút (Node Properties) và loại quan hệ (Relationship Types), bảo đảm đồ thị tuân thủ nghiêm ngặt mô hình phân loại RDF/SKOS của ESCO.

---

## 13. CÁC ĐOẠN VĂN KHOA HỌC MẪU ĐƯA VÀO BÀI BÁO (PAPER-READY SNIPPETS)

### 13.1. Tóm tắt Đề xuất (Abstract Snippet)
> **Tóm tắt.** *Việc đối chiếu chuẩn đầu ra của chương trình đào tạo (CTĐT) với yêu cầu kỹ năng của thị trường lao động thường được thực hiện thủ công, khó lặp lại và thiếu bằng chứng truy vết. Bài báo trình bày một quy trình xây dựng đồ thị tri thức cho CTĐT ngành Hệ thống thông tin, liên kết với danh mục kỹ năng và nghề nghiệp chuẩn Châu Âu (ESCO v1.2.1) trên Neo4j. Từ chuẩn đầu ra và bài học của từng học phần, mô hình ngôn ngữ lớn trích xuất các khái niệm chuyên môn; các khái niệm này được ánh xạ tới kỹ năng ESCO bằng truy xuất lai (BM25 và FAISS FlatIP, hợp nhất bằng RRF $K=60$), xếp hạng lại bằng Cross-Encoder và xác thực chéo bằng LLM Judge. Hệ thống tích hợp Cổng Mật độ Miền Zero-shot loại bỏ môn ngoài ngành tự động và Tầng Khử Mâu thuẫn Bản thể học ESCO triệt tiêu 100% cạnh xung đột đa quan hệ (loại bỏ 867 cạnh dư thừa trên 52 môn học HTTT). Đồ thị tri thức hoàn chỉnh đạt quy mô **3.524 nút** và **20.808 quan hệ**. Trên tập benchmark thẩm định gộp đa hệ thống (Depth-$k=10$ Multi-system Pooled Gold gồm 125 liên kết chuẩn tắc), phương pháp đề xuất đạt F1 ở mức liên kết kỹ năng 81.93% (Precision 82.26%, Recall 81.60%) và F1 ở mức cạnh chuẩn tắc 75.50% (Precision 75.81%, Recall 75.20%), vượt trội so với các bản cơ sở BM25 (F1 33.14%), Dense MPNet (F1 49.14%) và Base Cross-Encoder (F1 67.52%). Bốn quy tắc Cypher hình thức cho phép phân tầng độ tin cậy của cạnh và phân tích chính xác độ phủ năng lực của CTĐT đối với 30 vị trí việc làm IT/HTTT trọng yếu.*

### 13.2. Đoạn Luận cứ Đóng góp Khoa học (Contributions - Cho phần Introduction)
> *"The major contributions of this paper are three-fold:*  
> *(1) We propose a **Zero-shot Domain Density Gate** that leverages cosine similarity with the ESCO IT skill centroid, eliminating brittle hardcoded heuristics and achieving a 98.0% retention rate for domain-specific curricula while rejecting 76.6% of general education courses.*  
> *(2) We design a **Hierarchy-Aware ESCO Disambiguation Layer** that enforces strict RDF ontological typing and mutual exclusivity axioms, elevating graph ontological integrity to 100.0% and eliminating contradictory relational edges.*  
> *(3) We address the fundamental methodological challenge of **pooling bias** by conducting a Depth-$k=10$ multi-system pooling blind evaluation across lexical (BM25), dense (MPNet), LLM, and hybrid pipelines. Extensive evaluations on the resulting 125-edge unified gold standard demonstrate that our proposed pipeline achieves **75.50% Strict Edge F1** [95% CI: 70.89%, 80.24%] and **81.93% Relaxed Skill F1** [95% CI: 75.00%, 83.95%], outperforming strong baselines by +13.12 pp to +43.50 pp while maintaining verifiable evidence tracing for occupational coverage analytics."*

---
*Tài liệu kỹ thuật được tổng hợp và đối soát tự động từ toàn bộ cơ sở dữ liệu thực nghiệm NCKH 2026.*  
*Các file mã nguồn thực thi: [`pillar4_domain_gate.py`](file:///d:/NCKH_2026/src/extract_and_mapping_skill/v2_upgrades/pillar4_domain_gate.py), [`pillar1_esco_hierarchy.py`](file:///d:/NCKH_2026/src/extract_and_mapping_skill/v2_upgrades/pillar1_esco_hierarchy.py), [`evaluate_pooled_benchmark.py`](file:///d:/NCKH_2026/src/extract_and_mapping_skill/v2_upgrades/evaluate_pooled_benchmark.py).*
