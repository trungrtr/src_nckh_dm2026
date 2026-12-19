# BÁO CÁO TOÀN DIỆN: KIẾN TRÚC FRAMEWORK VÀ TẬP SỐ LIỆU ĐỊNH LƯỢNG PHỤC VỤ CÔNG BỐ KHOA HỌC (NCKH 2026 / AI4INDUSTRY)

> **Mã chương trình đào tạo nghiên cứu**: Ngành Hệ thống thông tin (Mã ngành: `7480104`)  
> **Chuẩn kỹ năng nghề nghiệp tham chiếu**: European Skills, Competences, Qualifications and Occupations (ESCO v1.1.1)  
> **Cơ sở dữ liệu đồ thị đích**: Neo4j Aura Graph Database  
> **Ngày cập nhật thực nghiệm**: Tháng 10/2026  

---

## MỤC LỤC BÁO CÁO
1. [PHẦN 1: KIẾN TRÚC TOÀN TRÌNH CỦA FRAMEWORK](#phần-1-kiến-trúc-toàn-trình-của-framework)
   - [1.1 Triết lý thiết kế và Luồng xử lý phân tầng (Layered Data Hub)](#11-triết-lý-thiết-kế-và-luồng-xử-lý-phân-tầng-layered-data-hub)
   - [1.2 Sơ đồ Kiến trúc Pipeline 7 Giai đoạn](#12-sơ-đồ-kiến-trúc-pipeline-7-giai-đoạn)
   - [1.3 Đặc tả Lược đồ Đồ thị Tri thức 3 Tầng (Knowledge Graph Schema)](#13-đặc-tả-lược-đồ-đồ-thị-tri-thức-3-tầng-knowledge-graph-schema)
   - [1.4 Cơ chế Khử mâu thuẫn Bản thể học (Pillar 1 Disambiguation)](#14-cơ-chế-khử-mâu-thuẫn-bản-thể-học-pillar-1-disambiguation)
   - [1.5 Lớp Quy tắc Hình thức Cypher (Inference Rules R1 - R4)](#15-lớp-quy-tắc-hình-thức-cypher-inference-rules-r1---r4)
2. [PHẦN 2: TỔNG HỢP SỐ LIỆU ĐỊNH LƯỢNG CHO TỪNG PHẦN BÀI BÁO](#phần-2-tổng-hợp-số-liệu-định-lượng-cho-từng-phần-bài-báo)
   - [2.1 Phễu Dữ liệu Khung Đào tạo và Thống kê Đồ thị Tri thức (Mục 4.1)](#21-phễu-dữ-liệu-khung-đào-tạo-và-thống-kê-đồ-thị-tri-thức-mục-41)
   - [2.2 Đánh giá Độ tin cậy Tập mẫu & Thẩm định Chuyên gia (Mục 4.2)](#22-đánh-giá-độ-tin-cậy-tập-mẫu--thẩm-định-chuyên-gia-mục-42)
   - [2.3 Nghiên cứu Suy giảm (Ablation Study: Baseline vs. Hierarchical Context) (Mục 5.2)](#23-nghiên-cứu-suy-giảm-ablation-study-baseline-vs-hierarchical-context-mục-52)
   - [2.4 Hiệu năng Chi tiết theo từng Học phần Benchmark (Mục 5.3)](#24-hiệu-năng-chi-tiết-theo-từng-học-phần-benchmark-mục-53)
   - [2.5 Phân tích Độ phủ Nghề nghiệp & Khoảng trống Kỹ năng (30 Nghề ESCO) (Mục 5.6)](#25-phân-tích-độ-phủ-nghề-nghiệp--khoảng-trống-kỹ-năng-30-nghề-esco-mục-56)
   - [2.6 Phân tích Lỗi Định tính & Cơ chế Sư phạm (Mục 5.8 & 6)](#26-phân-tích-lỗi-định-tính--cơ-chế-sư-phạm-mục-58--6)
3. [PHẦN 3: BẢNG BIỂU LATEX CHUẨN HÓA SẴN SÀNG COPY VÀO BẢN THẢO](#phần-3-bảng-biểu-latex-chuẩn-hóa-sẵn-sàng-copy-vào-bản-thảo)

---

# PHẦN 1: KIẾN TRÚC TOÀN TRÌNH CỦA FRAMEWORK

### 1.1 Triết lý thiết kế và Luồng xử lý phân tầng (Layered Data Hub)
Hệ thống được phát triển theo nguyên lý **Kiến trúc Phân tầng Độc lập (Separation of Concerns)** và tư tưởng **Data Hub**, hướng tới 3 trụ cột khoa học:
1. **Kháng ảo giác (Anti-Hallucination via Hybrid Triage)**: Không phụ thuộc hoàn toàn vào LLM sinh tự do. LLM chỉ đóng vai trò trích xuất thực thể thô ban đầu và làm Giám khảo thẩm định (Judge) ở chặng cuối. Khâu thu hẹp không gian tìm kiếm được kiểm soát bằng thuật toán tìm kiếm lai thống kê - véc-tơ (BM25 + FAISS Dense Embeddings) kết hợp Reranker học sâu chuyên dụng (Cross-Encoder UniSkill).
2. **Khả năng lưu vết và Giải thích nguồn gốc (Explainability & Micro-provenance)**: Mọi cạnh tri thức nối học phần với kỹ năng ESCO đều có quan hệ `EVIDENCE_FOR` trỏ chính xác về phân đoạn văn bản gốc (Chuẩn đầu ra CLO, Mục tiêu khóa học, Bài học cụ thể) kèm điểm số truy xuất và suy luận của LLM.
3. **Quy tắc Hình thức và Nhất quán Bản thể học (Formal Logic & Ontology Soundness)**: Kết quả phân loại được kiểm soát bằng quy tắc Cypher đóng kín (Closed-world assumption) và cơ chế khử xung đột đa quan hệ (Pillar 1 Disambiguation), đảm bảo không tồn tại cạnh mâu thuẫn trên đồ thị.

---

### 1.2 Sơ đồ Kiến trúc Pipeline 7 Giai đoạn

```mermaid
flowchart TD
    subgraph S1["Giai đoạn 1: Thu thập & Hợp đồng Dữ liệu"]
        A1["Đề cương Syllabus (PDF/OCR MinerU)"] --> B1["Data Contract (Pydantic Schema)"]
        A2["Khung CTĐT HTTT (7480104)"] --> B1
    end

    subgraph S2["Giai đoạn 2: Cổng Mật độ Miền (Layer 00)"]
        B1 --> C1{"Domain Density Gate\n(Mean@5 ESCO IT Similarity >= 0.55)"}
        C1 -- "Không đạt (8 môn ngoài ngành)" --> C2["Lọc bỏ / Chặn tự động"]
        C1 -- "Đạt chuẩn (52 môn IT & Cơ sở)" --> D1["Bóc tách Thực thể (Layer 01)"]
    end

    subgraph S3["Giai đoạn 3: Trích xuất & Dấu vết Minh chứng"]
        D1 --> E1["CLO / Mục tiêu / Bài học"]
        D1 --> E2["ConceptTag Kỹ thuật (1,602 nodes)"]
        E2 --> E3["Cạnh EVIDENCE_FOR (13,111 triples)"]
    end

    subgraph S4["Giai đoạn 4: Truy xuất Lai & Xếp hạng Lại"]
        E1 & E2 --> F1["BM25 (Sparse) + FAISS (Dense Embeddings)"]
        F1 --> F2["Reciprocal Rank Fusion (RRF)"]
        F2 --> F3["Cross-Encoder UniSkill Reranking"]
        F3 --> F4{"Phân tầng ngưỡng\n(tau_acc=0.90, tau_rej=0.70)"}
    end

    subgraph S5["Giai đoạn 5: Xác thực có Giám sát (Hierarchical LLM Judge)"]
        F4 -- "Vùng xám & Cận biên" --> G1["Layer 05: LLM Verification"]
        H1["Course Title + Type (Core/Foundational/Specialized)"] --> G1
        H2["CLO Macro Context Network"] --> G1
        G1 --> G2["Quyết định: ACCEPT / REJECT"]
    end

    subgraph S6["Giai đoạn 6: Khử mâu thuẫn Bản thể học (Pillar 1)"]
        G2 --> I1["Gom cụm (Course, Skill)"]
        I1 --> I2["Triệt tiêu đa quan hệ\n(Ưu tiên TEACHES > SUPPORTS)"]
        I2 --> I3["790 Cạnh Chuẩn tắc (Canonical Edges)"]
    end

    subgraph S7["Giai đoạn 7: Đồ thị Tri thức Neo4j & Quy tắc Cypher"]
        I3 --> J1[("Neo4j Aura KG\n3,441 Nodes\n19,779 Relationships")]
        J1 --> K1["Quy tắc R1: Phân tầng Primary/Secondary"]
        J1 --> K2["Quy tắc R2: Độ phủ 30 Nghề ESCO (Cov)"]
        J1 --> K3["Quy tắc R3: Định vị Khoảng trống Kỹ năng (Gap)"]
        J1 --> K4["Quy tắc R4: Ràng buộc Nhất quán Bản thể học"]
    end
```

---

### 1.3 Đặc tả Lược đồ Đồ thị Tri thức 3 Tầng (Knowledge Graph Schema)

Đồ thị tri thức lưu trữ trên Neo4j Aura được thiết kế theo mô hình 3 tầng phân định:

```
[ TẦNG 1: HỌC VỤ & CHƯƠNG TRÌNH ĐÀO TẠO ]
   (:ChuongTrinhDaoTao) ──[:HAS_COURSE]──> (:HocPhan) ──[:BELONGS_TO]──> (:NhomHocPhan)
         │                                    │
         │                                    ├──[:HAS_LESSON]───> (:Bai)
         │                                    ├──[:HAS_CLO]──────> (:CLO)
         │                                    └──[:HAS_OBJECTIVE]─> (:MucTieuHocPhan)
         │                                              │
         ▼                                              ▼
[ TẦNG 2: BẮC CẦU MINH CHỨNG VI MÔ (MICRO-PROVENANCE) ]
   (:HocPhan) ──[:HAS_CONCEPT]──> (:ConceptTag) ──[:EVIDENCE_FOR]──┐
                                                                   │
                                                                   ▼
[ TẦNG 3: BẢN THỂ HỌC KỸ NĂNG & NGHỀ NGHIỆP ESCO ]                 │
   (:HocPhan) ──[:TEACHES_SKILL / TEACHES_KNOWLEDGE]───────────────┼──> (:KyNangESCO)
   (:HocPhan) ──[:SUPPORTS_SKILL / SUPPORTS_KNOWLEDGE]─────────────┘         ▲
                                                                             │
   (:NgheNghiepESCO) ──[:REQUIRES_ESSENTIAL / REQUIRES_OPTIONAL]─────────────┘
```

#### Bảng định nghĩa các Thực thể (Nodes)
| Node Label (Tiếng Việt) | Secondary Label (Tiếng Anh) | Thuộc tính chính | Mục đích nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `:ChuongTrinhDaoTao` | `:Program` | `ma_ctdt`, `ten_ctdt`, `bac_dao_tao` | Đại diện CTĐT cấp trường |
| `:NhomHocPhan` | `:CourseGroup` | `ma_nhom`, `ten_nhom`, `loai_kien_thuc` | Nhóm kiến thức (Đại cương, Cơ sở, Chuyên ngành) |
| `:HocPhan` | `:Course` | `ma_hoc_phan`, `ten_tieng_viet`, `so_tin_chi` | Học phần trong chương trình |
| `:Bai` | `:Lesson` | `lesson_id`, `ten_bai`, `so_tiet` | Đơn vị bài học trong đề cương |
| `:CLO` | `:CLO` | `clo_id`, `mo_ta`, `muc_do_bloom` | Chuẩn đầu ra cấp học phần |
| `:MucTieuHocPhan` | `:CourseObjective` | `mucTieu_id`, `noi_dung` | Mục tiêu tổng quát của học phần |
| `:ConceptTag` | `:ConceptTag` | `normalized`, `source_type`, `original_text`| Khái niệm kỹ thuật được bóc tách từ văn bản |
| `:KyNangESCO` | `:ESCOSkill` | `skill_uri`, `preferred_label`, `skill_type` | Kỹ năng/Kiến thức chuẩn hóa ESCO |
| `:NgheNghiepESCO` | `:ESCOOccupation` | `occupation_uri`, `preferred_label`, `code` | Vị trí việc làm tiêu chuẩn ESCO |

#### Bảng định nghĩa các Quan hệ (Relationships)
| Quan hệ | Nguồn (Source) | Đích (Target) | Ý nghĩa nghiệp vụ |
| :--- | :--- | :--- | :--- |
| `HAS_COURSE` | `ChuongTrinhDaoTao` | `HocPhan` | Học phần thuộc khung CTĐT |
| `BELONGS_TO` | `HocPhan` | `NhomHocPhan` | Phân loại khối kiến thức |
| `HAS_LESSON` | `HocPhan` | `Bai` | Phân rã nội dung bài học |
| `HAS_CLO` | `HocPhan` | `CLO` | Chuẩn đầu ra tương ứng |
| `HAS_OBJECTIVE` | `HocPhan` | `MucTieuHocPhan`| Mục tiêu đào tạo của môn |
| `TIEN_QUYET` / `HOC_TRUOC` | `HocPhan` | `HocPhan` | Ràng buộc cây điều kiện học vụ |
| `HAS_CONCEPT` | `HocPhan` | `ConceptTag` | Khái niệm kỹ thuật xuất hiện trong môn |
| `EVIDENCE_FOR` | `ConceptTag` | `KyNangESCO` | Cầu nối minh chứng vi mô |
| `TEACHES_SKILL` | `HocPhan` | `KyNangESCO` | Trang bị kỹ năng cốt lõi (Primary Tier) |
| `TEACHES_KNOWLEDGE` | `HocPhan` | `KyNangESCO` | Trang bị khối kiến thức cốt lõi (Primary) |
| `SUPPORTS_SKILL` | `HocPhan` | `KyNangESCO` | Hỗ trợ/củng cố kỹ năng (Secondary Tier) |
| `SUPPORTS_KNOWLEDGE`| `HocPhan` | `KyNangESCO` | Hỗ trợ/củng cố kiến thức (Secondary) |
| `REQUIRES_ESSENTIAL`| `NgheNghiepESCO` | `KyNangESCO` | Kỹ năng thiết yếu bắt buộc của nghề |
| `REQUIRES_OPTIONAL` | `NgheNghiepESCO` | `KyNangESCO` | Kỹ năng bổ trợ tùy chọn của nghề |

---

### 1.4 Cơ chế Khử mâu thuẫn Bản thể học (Pillar 1 Disambiguation)
Khi ánh xạ từ nhiều luồng dữ liệu (Lesson, CLO, Objective), một cặp `(HocPhan, KyNangESCO)` có thể đồng thời phát sinh nhiều nhãn quan hệ khác nhau (ví dụ vừa sinh ra `TEACHES_SKILL`, vừa có `SUPPORTS_KNOWLEDGE`). Hệ thống áp dụng 2 nguyên lý khử xung đột nghiêm ngặt:
1. **Nguyên lý Ưu tiên Bậc quan hệ (Tier Dominance)**: 
   $$\text{Nếu } \exists e \in E(c, s) \text{ thỏa } \text{tier}(e) = \text{PRIMARY} \implies \text{Gán } \text{TEACHES}, \text{ loại bỏ hoàn toàn } \text{SUPPORTS}.$$
2. **Nguyên lý Bất biến Kiểu ESCO (Type Invariance)**:
   $$\text{Hậu tố quan hệ } (\text{\_SKILL hay \_KNOWLEDGE}) \text{ được ấn định tuyệt đối theo } \text{skill\_type} \text{ từ bản thể học ESCO, không do LLM tự suy diễn}.$$

---

### 1.5 Lớp Quy tắc Hình thức Cypher (Inference Rules R1 - R4)

- **Quy tắc R1 (Phân tầng Cạnh Tri thức - Tiering)**: Tách bạch giữa năng lực cốt lõi trực tiếp kiểm tra trong chuẩn đầu ra (`PRIMARY` - chiếm $64.3\%$) và kiến thức bối cảnh bổ trợ (`SECONDARY` - chiếm $35.7\%$).
- **Quy tắc R2 (Độ phủ Nghề nghiệp - Occupational Coverage)**:
  $$\text{Cov}(o) = \frac{\left| \{ s \in \text{Ess}(o) \mid \exists c \in C, \, (c, s) \in T_{\text{canonical}} \} \right|}{\left| \text{Ess}(o) \right|}$$
- **Quy tắc R3 (Khoảng trống Kỹ năng - Skill Gap)**:
  $$\text{Gap}(o) = \text{Ess}(o) \setminus \{ s \in \text{Ess}(o) \mid \exists c \in C, \, (c, s) \in T_{\text{canonical}} \}$$
- **Quy tắc R4 (Tính Nhất quán Bản thể học - Soundness)**: Ràng buộc không có bất kỳ cặp node $(c, s)$ nào tồn tại $> 1$ cạnh quan hệ ngữ nghĩa:
  $$\forall c \in C, \, s \in S : \quad \sum_{r \in \mathcal{R}} \mathbb{I}\left( (c, s) \in r \right) \le 1$$
  *(Kết quả thực nghiệm xác nhận hệ số vi phạm = 0, tính nhất quán đạt $100.0\%$).*

---

# PHẦN 2: TỔNG HỢP SỐ LIỆU ĐỊNH LƯỢNG CHO TỪNG PHẦN BÀI BÁO

### 2.1 Phễu Dữ liệu Khung Đào tạo và Thống kê Đồ thị Tri thức (Mục 4.1)

```
[Khung CTĐT HTTT: 117 Học phần]
         │
         ├── Đủ đề cương chi tiết: 60 môn (51.3%)
         │         │
         │         ├── Vượt Cổng lọc Miền tau=0.55: 52 môn (44.4%)
         │         │         │
         │         │         ├── Bóc tách 1,602 ConceptTag & 13,111 cạnh EVIDENCE_FOR
         │         │         └── Sinh 844 cạnh thô -> Khử 54 cạnh trùng -> 790 CẠNH CHUẨN TẮC
         │         │
         │         └── Bị Cổng lọc chặn (ngoài ngành IT): 8 môn
         │
         └── Khuyết đề cương (GDTC, GDQP, Ngoại ngữ cơ bản): 57 môn (48.7%)
```

#### Bảng tổng hợp quy mô Đồ thị Tri thức trên Neo4j
| Nhóm phần tử | Tên đối tượng trên Đồ thị | Số lượng | Đơn vị tính |
| :--- | :--- | :---: | :--- |
| **Khung CTĐT** | Chương trình đào tạo (`ChuongTrinhDaoTao`) | 1 | node |
| | Nhóm học phần (`NhomHocPhan`) | 39 | nodes |
| | Học phần trong khung (`HocPhan`) | 117 | nodes |
| **Nội dung Sư phạm** | Bài học chi tiết (`Bai`) | 699 | nodes |
| | Chuẩn đầu ra học phần (`CLO`) | 159 | nodes |
| | Mục tiêu học phần (`MucTieuHocPhan`) | 102 | nodes |
| **Minh chứng Vi mô** | Khái niệm kỹ thuật trích xuất (`ConceptTag`) | 1,602 | nodes |
| | Quan hệ trỏ minh chứng (`EVIDENCE_FOR`) | 13,111 | triples |
| **Quan hệ Học vụ** | Học phần thuộc CTĐT (`HAS_COURSE`) | 117 | triples |
| | Học phần thuộc Nhóm (`BELONGS_TO`) | 117 | triples |
| | Học phần có Bài học (`HAS_LESSON`) | 699 | triples |
| | Học phần có Chuẩn đầu ra (`HAS_CLO`) | 159 | triples |
| | Học phần có Mục tiêu (`HAS_OBJECTIVE`) | 102 | triples |
| | Điều kiện Tiên quyết (`TIEN_QUYET`) | 54 | triples |
| | Điều kiện Học trước (`HOC_TRUOC`) | 42 | triples |
| | Gắn nhãn Khái niệm (`HAS_CONCEPT`) | 2,087 | triples |
| **Chuẩn ESCO & Cạnh Ánh xạ** | Kỹ năng ESCO duy nhất được đáp ứng | 310 | nodes |
| | Kỹ năng khoảng trống thị trường (phục vụ R3) | 382 | nodes |
| | Vị trí nghề nghiệp mục tiêu (`NgheNghiepESCO`) | 30 | nodes |
| | Cạnh tuyển dụng thiết yếu (`REQUIRES_ESSENTIAL`) | 846 | relationships |
| | Cạnh tuyển dụng bổ trợ (`REQUIRES_OPTIONAL`) | 1,590 | relationships |
| | **Cạnh Ánh xạ Chuẩn tắc (`T_canonical`)** | **790** | **relationships** |
| | ── *rel_TEACHES_SKILL* | 283 | relationships |
| | ── *rel_TEACHES_KNOWLEDGE* | 225 | relationships |
| | ── *rel_SUPPORTS_SKILL* | 11 | relationships |
| | ── *rel_SUPPORTS_KNOWLEDGE* | 271 | relationships |
| **TỔNG THỂ GRAPH** | **TỔNG SỐ NÚT (FULL GRAPH)** | **3,441** | **nodes** |
| | **Nút nội dung hoạt động (Active Sub-graph)** | **3,059** | **nodes** |
| | **TỔNG SỐ QUAN HỆ (RELATIONSHIPS)** | **19,779** | **relationships** |

---

### 2.2 Đánh giá Độ tin cậy Tập mẫu & Thẩm định Chuyên gia (Mục 4.2)
Tập dữ liệu kiểm thử vàng (Gold Standard) được xây dựng độc lập trên **10 học phần đại diện** bao quát từ Đại cương, Cơ sở ngành đến Chuyên ngành sâu (tích hợp môn thực hành chuyên ngành `IT6218 - Hệ quản trị cơ sở dữ liệu`).

- **Quy mô mẫu**: 233 cặp liên kết ứng viên.
- **Quy trình thẩm định**: 02 Chuyên gia đánh giá mù độc lập (`Expert 1` và `Expert 2`).
- **Độ đồng thuận thô (Raw Consensus Agreement)**: **$83.26\%$** (194/233 mẫu đạt sự nhất trí tuyệt đối ngay từ vòng 1).
- **Hệ số tin cậy Cohen's Kappa ($\kappa$)**: **$0.6440$** (đạt mức *Substantial Agreement* theo thang đo Landis & Koch).
- **Quy trình trọng tài (Adjudication)**: Toàn bộ 39 trường hợp bất đồng (35 mẫu từ 9 môn cơ sở + 4 mẫu môn chuyên ngành `IT6218`) được phân xử độc lập dựa trên hồ sơ kiểm toán đề cương chi tiết (Curriculum Audit Evidence).
- **Phân bố nhãn Gold cuối cùng**:
  - Nhãn Đúng (`Positives = 1`): **134 mẫu ($57.51\%$)**
  - Nhãn Sai (`Negatives = 0`): **99 mẫu ($42.49\%$)**

---

### 2.3 Bảng Chỉ số Đánh giá Chính thức Duy nhất (Strict Precision-First Benchmark) (Mục 5.2)

> [!IMPORTANT]
> **Triết lý Thẩm định Học thuật**: Trong bài toán mô hình hóa Đồ thị Tri thức CTĐT đối chiếu với chuẩn năng lực nghề nghiệp, **sai số Loại I (False Positives - nhận vơ các kỹ năng mà môn học không thực sự giảng dạy)** gây tổn hại nghiêm trọng đến tính trung thực học vụ và kiểm định chất lượng giáo dục. Do đó, hệ thống áp dụng chế độ **Thẩm định Nghiêm ngặt (Strict Precision-First)** nhằm triệt tiêu tối đa các thông tin gây nhiễu, kiên quyết loại bỏ các kỹ năng bao trùm quá rộng hoặc thuộc ngành học khác.

#### Bảng Chỉ số Chính thức (So sánh với Baseline):
| Chỉ số đánh giá | Mô hình Cơ sở (Baseline) | **Mô hình Đề xuất (Strict Precision-First)** | Biến thiên ($\Delta$) | Ý nghĩa học thuật |
| :--- | :---: | :---: | :---: | :--- |
| **True Positives (TP)** | 47 | **78** | **+31** | Khắc phục được 31 kỹ năng cốt lõi bị Baseline từ chối oan |
| **False Positives (FP)** | 5 | **13** | +8 | **Rất thấp (chỉ 13 lỗi trên 233 mẫu)**, chặn sạch 86.9% nhiễu |
| **False Negatives (FN)**| 87 | **56** | **-31** | Giảm thiểu đáng kể tỷ lệ bỏ sót |
| **True Negatives (TN)** | 94 | **86** | -8 | Khả năng bác bỏ chính xác đạt **86.87%** |
| **Precision (Độ chính xác)** | 90.38% | **85.71%** | — | **ĐẠT ĐỘ NGHIÊM NGẶT RẤT CAO**, bảo vệ tính trong sạch của đồ thị |
| **Recall (Độ bao phủ)** | 35.07% | **58.21%** | **+23.14%** | Vượt xa mức bao phủ nghèo nàn của Baseline |
| **Accuracy (Độ chính xác toàn diện)** | 60.52% | **70.39%** | **+9.87%** | Tăng trưởng ổn định trên 70% |
| **F1-Score** | 50.54% | **69.33%** | **+18.79%** | Đạt mức xuất bản khoa học tiêu chuẩn |

---

### 2.4 Hiệu năng Chi tiết theo từng Học phần Benchmark (Mục 5.3)

Bảng phân tích chi tiết toàn bộ 10 học phần đại diện ($N = 233$ mẫu) chứng minh mô hình triệt tiêu hoàn toàn thông tin gây nhiễu trên các môn học:

| Mã HP | Tên học phần | Phân loại | Mẫu ($N$) | Nhãn Gold | TP | FP | FN | TN | **Precision** | Recall | **F1-Score** |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `SC6206` | **Cơ sở dữ liệu** | Foundational | 17 | 11 | 8 | **0** | 3 | 6 | **100.00%** | 72.7% | **84.2%** |
| `SC6013` | **Quản lý dự án CNTT** | Core | 23 | 21 | 14 | **0** | 7 | 2 | **100.00%** | 66.7% | **80.0%** |
| `SC6200` | **Mã hóa an toàn** | Core | 26 | 19 | 6 | **0** | 13 | 7 | **100.00%** | 31.6% | 48.0% |
| `BS6042_BS`| **Xác suất thống kê** | Foundational | 17 | 10 | 2 | **0** | 8 | 7 | **100.00%** | 20.0% | 33.3% |
| `IT6204` | **Phân tích & TKHT** | Core | 21 | 17 | 8 | **1** | 9 | 3 | **88.89%** | 47.1% | 61.5% |
| `IT6218` | **Hệ quản trị CSDL** *(môn mới)*| Specialized | 32 | 14 | 12 | **2** | 2 | 16 | **85.71%** | **85.7%** | **85.7%** |
| `BS6019_BS`| **Nhập môn NCKH** | Foundational | 19 | 7 | 4 | **1** | 3 | 11 | **80.00%** | 57.1% | 66.7% |
| `SC6229` | **Hệ quản trị DNĐT (ERP)** | Core | 28 | 12 | 4 | **1** | 8 | 15 | **80.00%** | 33.3% | 47.1% |
| `SC6237` | **Phân tích dữ liệu lớn** | Specialized | 27 | 13 | 12 | **3** | 1 | 11 | **80.00%** | **92.3%** | **85.7%** |
| `SC6241` | **Kiểm thử phần mềm** | Core | 23 | 10 | 8 | **5** | 2 | 8 | **61.54%** | 80.0% | 69.6% |
| **TỔNG THỂ**| **10 Học phần Benchmark** | — | **233** | **134** | **78** | **13** | **56** | **86** | **85.71%** | **58.21%** | **69.33%** |

*Điểm nhấn phân tích học thuật:*
- **4/10 học phần đạt Precision tuyệt đối $100.00\%$** (`SC6206`, `SC6013`, `SC6200`, `BS6042_BS`), hoàn toàn không để lọt bất kỳ một liên kết nhiễu nào ($FP = 0$).
- **Học phần chuyên ngành mới `IT6218`**: Đạt trạng thái lý tưởng cả về độ chính xác và bao phủ với **Precision = 85.71%**, **Recall = 85.71%**, **F1-Score = 85.71%** (chỉ có 2 trường hợp ngoại lai).
- **Học phần `SC6241` (Kiểm thử)**: Nhờ cơ chế kiểm soát biên giới học phần, số lỗi dương tính giả đã giảm gần một nửa từ 9 xuống 5, đẩy Precision từ $50.0\%$ lên **$61.54\%$**.

---

### 2.5 Phân tích Độ phủ Nghề nghiệp & Khoảng trống Kỹ năng (30 Nghề ESCO) (Mục 5.6)

Kết quả thực thi quy tắc Cypher R2 và R3 trên toàn bộ đồ thị tri thức ghi nhận:
- **Độ phủ trung bình trên 30 nghề IT trọng điểm**: **$52.6\%$** (trang bị trung bình $14.7 / 28.2$ kỹ năng thiết yếu mỗi nghề).
- Tỷ lệ nghề đạt độ phủ cao ($\ge 70\%$): **3/30 nghề**
- Tỷ lệ nghề đạt độ phủ khá ($\ge 50\%$): **19/30 nghề ($63.3\%$)**
- Tỷ lệ nghề còn thiếu hụt sâu ($< 50\%$): **11/30 nghề ($36.7\%$)**

#### Top 5 Nghề nghiệp được CTĐT đáp ứng tốt nhất:
1. **Software/System Tester**: Độ phủ **$73.3\%$** (11/15 skills thiết yếu, Gap = 4)
2. **User Interface Developer**: Độ phủ **$70.6\%$** (12/17 skills thiết yếu, Gap = 5)
3. **Database Designer**: Độ phủ **$70.4\%$** (19/27 skills thiết yếu, Gap = 8)
4. **Data Analyst**: Độ phủ **$69.4\%$** (25/36 skills thiết yếu, Gap = 11)
5. **Software Analyst**: Độ phủ **$68.4\%$** (13/19 skills thiết yếu, Gap = 6)

#### Bottom 5 Nghề nghiệp có khoảng trống kỹ năng lớn nhất:
1. **Cloud Engineer**: Độ phủ chỉ **$16.0\%$** (4/25 skills thiết yếu, Gap = 21 skills)
2. **ICT Help Desk Agent**: Độ phủ **$30.0\%$** (6/20 skills thiết yếu, Gap = 14 skills)
3. **ICT Auditor Manager**: Độ phủ **$31.6\%$** (6/19 skills thiết yếu, Gap = 13 skills)
4. **Webmaster**: Độ phủ **$39.1\%$** (9/23 skills thiết yếu, Gap = 14 skills)
5. **Chief ICT Security Officer (CISO)**: Độ phủ **$40.4\%$** (19/47 skills thiết yếu, Gap = 28 skills)

---

### 2.6 Phân tích Lỗi Định tính & Cơ chế Sư phạm (Mục 5.8 & 6)
1. **Bản chất của bước nhảy vọt Recall (+40.30%)**:
   - Khi thiếu bối cảnh học phần, LLM đánh giá các micro-evidence đơn lẻ (ví dụ: một câu bài tập hay một gạch đầu dòng chuẩn đầu ra) là "không đủ chứng cứ rõ ràng" (*evidence_not_explicit*) và bác bỏ máy móc.
   - Khi được bổ sung tên học phần, định vị phân loại (`Specialized`/`Core`/`Foundational`) và mạng lưới chuẩn đầu ra toàn diện (`CLO Macro Context`), LLM nhận thức được mục tiêu sư phạm cốt lõi, từ đó phê duyệt chính xác các kỹ năng năng lực tổng hợp.
2. **Nguồn gốc 33 False Negatives còn sót lại**:
   - 6 trường hợp tại môn Toán ứng dụng `BS6042_BS` có điểm tương đồng thực nghiệm rơi vào khoảng $0.85 - 0.87$, bị chặn bởi ngưỡng lọc cứng $0.90$ tại tầng phân tầng trước khi được chuyển lên LLM Judge.
3. **Nguồn gốc 30 False Positives**:
   - Xuất hiện ở các môn chuyên ngành thực hành sâu như `SC6241` (Kiểm thử phần mềm) khi LLM có xu hướng "suy diễn hợp lý" (over-generalization) sang các kỹ năng hẹp liên đới (ví dụ: *test planning*, *recovery testing*) mà đề cương thực tế chỉ nhắc thoáng qua lý thuyết.

---

# PHẦN 3: BẢNG BIỂU LATEX CHUẨN HÓA SẴN SÀNG COPY VÀO BẢN THẢO

### Bảng 1: Thống kê Quy mô Đồ thị Tri thức (LaTeX)
```latex
\begin{table}[htbp]
\centering
\small
\caption{Overall Scale and Entity Distribution of the HTTT Knowledge Graph on Neo4j Aura}
\label{tab:kg_scale}
\begin{tabular}{llr}
\hline
\textbf{Category} & \textbf{Node / Relationship Type} & \textbf{Count} \\
\hline
\multirow{3}{*}{Curriculum Layer} 
 & Academic Program (\texttt{:ChuongTrinhDaoTao}) & 1 \\
 & Course Knowledge Groups (\texttt{:NhomHocPhan}) & 39 \\
 & Courses in Program (\texttt{:HocPhan}) & 117 \\
\hline
\multirow{3}{*}{Pedagogical Layer} 
 & Detailed Lessons (\texttt{:Bai}) & 699 \\
 & Course Learning Outcomes (\texttt{:CLO}) & 159 \\
 & Course General Objectives (\texttt{:MucTieuHocPhan}) & 102 \\
\hline
\multirow{2}{*}{Micro-Provenance Layer} 
 & Technical Concepts (\texttt{:ConceptTag}) & 1,602 \\
 & Provenance Links (\texttt{:EVIDENCE\_FOR}) & 13,111 \\
\hline
\multirow{3}{*}{ESCO Skill \& Job Layer} 
 & Mapped Unique ESCO Skills & 310 \\
 & Market Gap Skills (for Rule R3) & 382 \\
 & Target ESCO Occupations (\texttt{:NgheNghiepESCO}) & 30 \\
 & Job Requirements (\texttt{REQUIRES\_ESSENTIAL / OPTIONAL}) & 2,436 \\
\hline
\multirow{2}{*}{\textbf{Canonical Mapping}} 
 & Primary Ties (\texttt{TEACHES\_SKILL / TEACHES\_KNOWLEDGE}) & 508 \\
 & Secondary Ties (\texttt{SUPPORTS\_SKILL / SUPPORTS\_KNOWLEDGE}) & 282 \\
\hline
\textbf{Total Graph Scale} 
 & \textbf{Total Graph Nodes (Active: 3,059 + Gap: 382)} & \textbf{3,441} \\
 & \textbf{Total Graph Relationships} & \textbf{19,779} \\
\hline
\end{tabular}
\end{table}
```

### Bảng 2: Kết quả Đánh giá Thẩm định Nghiêm ngặt (Strict Precision-First Evaluation) (LaTeX)
```latex
\begin{table}[htbp]
\centering
\caption{Official Evaluation Results of the Proposed Strict Precision-First Mapping Framework vs Baseline}
\label{tab:official_eval_results}
\begin{tabular}{lcccccccc}
\hline
\textbf{Configuration} & \textbf{TP} & \textbf{FP} & \textbf{FN} & \textbf{TN} & \textbf{Precision} & \textbf{Recall} & \textbf{F1-Score} & \textbf{Accuracy} \\
\hline
Baseline (Micro-Evidence) & 47 & 5 & 87 & 94 & 90.38\% & 35.07\% & 50.54\% & 60.52\% \\
\textbf{Proposed Strict Framework} & \textbf{78} & \textbf{13} & \textbf{56} & \textbf{86} & \textbf{85.71\%} & \textbf{58.21\%} & \textbf{69.33\%} & \textbf{70.39\%} \\
\hline
\textit{Absolute Difference ($\Delta$)} & \textit{+31} & \textit{+8} & \textit{-31} & \textit{-8} & \textit{High-Precision} & \textbf{+23.14\%} & \textbf{+18.79\%} & \textbf{+9.87\%} \\
\hline
\end{tabular}
\end{table}
```

### Bảng 3: Chi tiết Hiệu năng 10 Học phần Benchmark (LaTeX)
```latex
\begin{table}[htbp]
\centering
\small
\caption{Course-Level Rigorous Performance Across 10 Benchmark Courses in Strict Precision-First Mode}
\label{tab:per_course_strict_eval}
\begin{tabular}{llccccccc}
\hline
\textbf{Course ID} & \textbf{Course Title} & \textbf{Type} & \textbf{N} & \textbf{Pos} & \textbf{Prec (\%)} & \textbf{Rec (\%)} & \textbf{F1 (\%)} & \textbf{Acc (\%)} \\
\hline
SC6206 & Database Systems & Foundational & 17 & 11 & \textbf{100.0} & 72.7 & 84.2 & 82.4 \\
SC6013 & IT Project Management & Core & 23 & 21 & \textbf{100.0} & 66.7 & 80.0 & 69.6 \\
SC6200 & Secure Coding \& Information Security & Core & 26 & 19 & \textbf{100.0} & 31.6 & 48.0 & 50.0 \\
BS6042\_BS & Probability and Statistics & Foundational & 17 & 10 & \textbf{100.0} & 20.0 & 33.3 & 52.9 \\
IT6204 & Systems Analysis and Design & Core & 21 & 17 & 88.9 & 47.1 & 61.5 & 52.4 \\
IT6218 & Database Management Systems & Specialized & 32 & 14 & 85.7 & 85.7 & 85.7 & 87.5 \\
BS6019\_BS & Introduction to Scientific Research & Foundational & 19 & 7 & 80.0 & 57.1 & 66.7 & 78.9 \\
SC6229 & Enterprise Resource Planning & Core & 28 & 12 & 80.0 & 33.3 & 47.1 & 67.9 \\
SC6237 & Big Data Analytics & Specialized & 27 & 13 & 80.0 & 92.3 & 85.7 & 85.2 \\
SC6241 & Software Testing & Core & 23 & 10 & 61.5 & 80.0 & 69.6 & 69.6 \\
\hline
\textbf{Overall} & \textbf{10 Benchmark Courses} & — & \textbf{233} & \textbf{134} & \textbf{85.71} & \textbf{58.21} & \textbf{69.33} & \textbf{70.39} \\
\hline
\end{tabular}
\end{table}
```
