# BÁO CÁO KỸ THUẬT: CẤU HÌNH, THAM SỐ, CHỈ SỐ ĐỊNH LƯỢNG VÀ CƠ CHẾ PIPELINE TOÀN TRÌNH (NCKH 2026)

> **Dự án**: Nghiên cứu & Xây dựng Đồ thị Tri thức Ánh xạ Chuẩn đầu ra Học phần sang Bản thể học Kỹ năng ESCO  
> **Chương trình đào tạo áp dụng**: Ngành Hệ thống Thông tin (Mã ngành: `7480104`), Trình độ: Đại học  
> **Bản thể học tham chiếu**: ESCO v1.1.1 (European Skills, Competences, Qualifications and Occupations)  
> **Hệ quản trị Đồ thị**: Neo4j Aura Graph Database  

---

## MỤC LỤC BÁO CÁO
1. [TỔNG QUAN VÀ SƠ ĐỒ DÒNG CHẢY DỮ LIỆU TOÀN TRÌNH](#1-tổng-quan-và-sơ-đồ-dòng-chảy-dữ-liệu-toàn-trình)
2. [CHI TIẾT KIẾN TRÚC PIPELINE THEO TỪNG GIAI ĐOẠN](#2-chi-tiết-kiến-trúc-pipeline-theo-từng-giai-đoạn)
3. [BẢNG CẤU HÌNH MÔ HÌNH VÀ SIÊU THAM SỐ HỆ THỐNG](#3-bảng-cấu-hình-mô-hình-và-siêu-tham-số-hệ-thống)
4. [TỔNG HỢP CÁC SỐ LƯỢNG CHỈ SỐ ĐỊNH LƯỢNG](#4-tổng-hợp-các-số-lượng-chỉ-số-định-lượng)
   - [4.1 Phễu dữ liệu Chương trình đào tạo & Đề cương](#41-phễu-dữ-liệu-chương-trình-đào-tạo--đề-cương)
   - [4.2 Thống kê Quy mô Đồ thị Tri thức trên Neo4j Aura](#42-thống-kê-quy-mô-đồ-thị-tri-thức-trên-neo4j-aura)
   - [4.3 Thẩm định Chuyên gia & Độ tin cậy Tập mẫu Gold Standard](#43-thẩm-định-chuyên-gia--độ-tin-cậy-tập-mẫu-gold-standard)
   - [4.4 So sánh Hiệu năng Thực nghiệm qua 3 Chế độ (Baseline vs Balanced vs Strict)](#44-so-sánh-hiệu-năng-thực-nghiệm-qua-3-chế-độ-baseline-vs-balanced-vs-strict)
   - [4.5 Thống kê Độ phủ & Khoảng trống trên 30 Nghề nghiệp ESCO](#45-thống-kê-độ-phủ--khoảng-trống-trên-30-nghề-nghiệp-esco)
5. [CÁC ĐIỂM QUAN TRỌNG VÀ CHỐT CHẶN BẢO VỆ CỦA LUỒNG (CRITICAL GUARDRAILS)](#5-các-điểm-quan-trọng-và-chốt-chặn-bảo-vệ-của-luồng-critical-guardrails)

---

## 1. TỔNG QUAN VÀ SƠ ĐỒ DÒNG CHẢY DỮ LIỆU TOÀN TRÌNH

Hệ thống được thiết kế theo **Kiến trúc Phân tầng (Layered Architecture)** với mô hình **Data Hub khép kín**. Toàn bộ dữ liệu đề cương phi cấu trúc được chuẩn hóa qua giao thức hợp đồng dữ liệu (*Data Contract*), thu hẹp không gian tìm kiếm bằng học máy truyền thống, kiểm soát ảo giác qua LLM Judge có giám sát ngữ cảnh, và neo chặn bằng quy tắc hình thức bản thể học.

```mermaid
flowchart TD
    subgraph G1["Giai đoạn 1: Nạp & Chuẩn hóa Dữ liệu"]
        A1["Syllabus PDF / OCR MinerU"] --> B1["Data Contract Schema\n(Pydantic Validation)"]
        A2["Khung CTĐT HTTT (117 môn)"] --> B1
        B1 --> C1["4 File Hợp đồng JSON:\nhoc_phan, muc_tieu, clo, bai_hoc"]
    end

    subgraph G2["Giai đoạn 2: Cổng Mật độ Miền Zero-shot"]
        C1 --> D1{"Layer 00: Domain Density Gate\nMean@5 Sim(Course, ESCO_IT) >= 0.55"}
        D1 -- "Không đạt (8 môn ngoài ngành)" --> D2["Chặn & Lọc bỏ tự động"]
        D1 -- "Đạt chuẩn (52 môn IT & Cơ sở)" --> E1["Luồng Trích xuất Thực thể"]
    end

    subgraph G3["Giai đoạn 3: Bóc tách Thực thể & Lưu vết Minh chứng"]
        E1 --> F1["Layer 01: Entity Mention Extraction\n(ESCOXLM-R + Gemini Flash-Lite Fallback)"]
        F1 --> F2["Layer 02: Bilingual Translation\n(Enrichment Tiếng Việt -> Tiếng Anh)"]
        F2 --> F3["Đơn vị Minh chứng Vi mô (Evidence Units):\nCLO, Mục tiêu, Bài học, ConceptTag"]
        F3 --> F4["Quan hệ EVIDENCE_FOR (13,111 triples)"]
    end

    subgraph G4["Giai đoạn 4: Truy xuất Lai & Reranking"]
        F3 --> H1["Dense Search: FAISS Vector (Top-50)\nEmbedding: multilingual-mpnet-base-v2"]
        F3 --> H2["Sparse Search: BM25 Lexical (Top-50)"]
        H1 & H2 --> H3["Reciprocal Rank Fusion (RRF, k=60)"]
        H3 --> H4["Layer 04: Cross-Encoder UniSkill Reranking\nScore = 0.8*Rerank + 0.2*RRF (Top-100)"]
        H4 --> H5{"Phân luồng Ngưỡng Triage:\ntau_primary=0.90, tau_secondary=0.82"}
    end

    subgraph G5["Giai đoạn 5: Thẩm định LLM Giám khảo"]
        H5 --> I1["Layer 05: LLM Verification (Judge)\nModel: gemini-3.1-flash-lite, Temp=0.0"]
        J1["Course Title + Level (Foundational/Core/Specialized)"] --> I1
        J2["Curriculum Structure: CLO & Modules Macro-Context"] --> I1
        I1 --> I2["Phân định Quyết định: ACCEPT / REVIEW / REJECT"]
    end

    subgraph G6["Giai đoạn 6: Khử mâu thuẫn Bản thể học"]
        I2 --> K1["Gom cụm ứng viên theo cặp (Course, Skill)"]
        K1 --> K2["Pillar 1 Disambiguation:\nƯu tiên TEACHES > SUPPORTS\nÉp kiểu skill_type ESCO bất biến"]
        K2 --> K3["790 Cạnh Chuẩn tắc (Canonical Triples)"]
    end

    subgraph G7["Giai đoạn 7: Đồ thị Tri thức Neo4j & Quy tắc Cypher"]
        K3 --> L1[("Neo4j Aura KG\n3,441 Nodes | 19,779 Edges")]
        L1 --> M1["Quy tắc R1: Phân tầng Primary (64.3%) / Secondary (35.7%)"]
        L1 --> M2["Quy tắc R2: Tính Độ phủ 30 Nghề ESCO (Cov)"]
        L1 --> M3["Quy tắc R3: Định vị Khoảng trống Kỹ năng (Gap)"]
        L1 --> M4["Quy tắc R4: Kiểm tra Nhất quán Bản thể học (Soundness=100%)"]
    end
```

---

## 2. CHI TIẾT KIẾN TRÚC PIPELINE THEO TỪNG GIAI ĐOẠN

### Giai đoạn 1: Thu thập, Số hóa và Hợp đồng Dữ liệu (Data Ingestion & Contract)
* **OCR Đề cương**: Sử dụng công cụ `MinerU` trích xuất nội dung văn bản từ các tệp đề cương định dạng PDF (kể cả dạng quét scan), giữ nguyên phân đoạn tiêu đề và bảng biểu.
* **Cơ chế Completion**: Với các đề cương đại cương bị khuyết thiếu mục tiêu hoặc chuẩn đầu ra, hệ thống áp dụng LLM Completion có kiểm duyệt tay (*Human-in-the-loop 100%*).
* **Chuẩn hóa Hợp đồng**: Toàn bộ dữ liệu được đóng gói thành 4 tệp JSON chuẩn hóa thông qua `Pydantic Schema`:
  1. `hoc_phan.json`: Định danh học phần, tên tiếng Việt/Anh, số tín chỉ, loại khối kiến thức.
  2. `muc_tieu.json`: Các mục tiêu chung của môn học ($G_1, G_2...$).
  3. `clo.json`: Chuẩn đầu ra chi tiết của học phần kèm mã mức độ tư duy Bloom.
  4. `bai_hoc.json`: Danh mục bài giảng lý thuyết và buổi thực hành theo số tiết.

### Giai đoạn 2: Cổng Mật độ Miền Zero-shot (Layer 00 - Domain Density Gate)
* **Mục tiêu**: Loại bỏ sớm các môn học không thuộc khối CNTT/Khoa học tính toán (như Triết học, Pháp luật, Thể chất, Lịch sử Đảng...) trước khi đẩy vào pipeline bóc tách tốn kém chi phí token.
* **Thuật toán**: Tính khoảng cách véc-tơ ngữ nghĩa Cosine trung bình của 5 thực thể kỹ thuật đầu tiên trong đề cương với tâm cụm véc-tơ ESCO miền CNTT (`ESCO ICT Domain Centroid`).
* **Quy tắc quyết định**: Nếu $\text{Mean@5} < \tau_{\text{gate}} = 0.55$, môn học tự động bị chặn.

### Giai đoạn 3: Bóc tách Thực thể & Tiểu đồ thị Minh chứng (Micro-Provenance)
* **Bóc tách đa mô hình (Ensemble NLP)**: Chạy song song `ESCOXLM-R` (chuyên trích xuất thực thể kỹ năng/kiến thức) và fallback bằng `gemini-3.1-flash-lite` (Zero-shot Batching) để trích xuất các cụm danh từ kỹ thuật (*Mentions*).
* **Làm giàu song ngữ (Layer 02)**: Mọi khái niệm tiếng Việt được tự động dịch sang tiếng Anh để tương thích với từ điển chuẩn của ESCO Châu Âu.
* **Tạo lập dấu vết minh chứng**: Mọi khái niệm `ConceptTag` đều tạo cạnh `EVIDENCE_FOR` trỏ trực tiếp đến `evidence_id` của phân đoạn văn bản gốc (CLO, Mục tiêu, Bài học).

### Giai đoạn 4: Truy xuất Lai & Xếp hạng Lại (Hybrid Retrieval & Reranking)
* **Truy xuất song song**:
  * *Dense Retrieval*: Sử dụng véc-tơ dày từ mô hình `sentence-transformers/paraphrase-multilingual-mpnet-base-v2` lưu trữ trên chỉ mục `FAISS` (Top-50 ứng viên).
  * *Sparse Retrieval*: Sử dụng tần suất từ vựng nghịch đảo trên chỉ mục `BM25` (Top-50 ứng viên).
* **Hợp nhất RRF (Reciprocal Rank Fusion)**:
  $$\text{Score}_{\text{RRF}}(s) = \sum_{m \in \{\text{Dense}, \text{Sparse}\}} \frac{1}{K_{\text{rrf}} + \text{rank}_m(s)}, \quad K_{\text{rrf}} = 60$$
* **Reranking học sâu (Layer 04)**: Đưa Top-100 ứng viên qua mô hình Cross-Encoder `nurlanm/UniSkill_Bert`. Điểm tổng hợp được tính theo trọng số:
  $$\text{Score}_{\text{final}} = 0.8 \times \text{Score}_{\text{CrossEncoder}} + 0.2 \times \text{Score}_{\text{RRF}}$$

### Giai đoạn 5: Xác thực có Giám sát bằng Ngữ cảnh Phân cấp (Layer 05 - LLM Judge)
* **Vấn đề giải quyết**: Khắc phục hiện tượng "mù ngữ cảnh" (khi LLM chỉ nhìn một trích dẫn vi mô ngắn ngủi nên từ chối máy móc các kỹ năng tổng hợp cốt lõi).
* **Cấu trúc Hierarchical Evidence Context**:
  * Tiêu đề học phần (`course_title`).
  * Định vị phân tầng đào tạo (`course_type`: `SPECIALIZED`, `CORE`, `FOUNDATIONAL`).
  * Mạng lưới ngữ cảnh vĩ mô (`macro_context_json`): Toàn bộ danh sách CLO, Mục tiêu và tiêu đề các bài giảng chính.
* **Cơ chế thẩm định**: LLM thẩm định tính sở hữu học thuật, kiểm tra điều kiện minh chứng trực tiếp và sinh trích dẫn nguyên văn (*contiguous quote*).

### Giai đoạn 6: Khử mâu thuẫn Bản thể học (Pillar 1 Disambiguation)
* **Triệt tiêu mâu thuẫn đa quan hệ**: Khi một cặp `(HocPhan, KyNangESCO)` phát sinh nhiều loại quan hệ từ các luồng khác nhau, hệ thống áp dụng:
  * *Nguyên tắc Ưu tiên Bậc (Tier Dominance)*: Nếu có ít nhất một luồng đạt mức `PRIMARY` $\implies$ Toàn bộ gán là `TEACHES`, xóa bỏ `SUPPORTS`.
  * *Nguyên tắc Bất biến Kiểu ESCO (Type Invariance)*: Hậu tố `_SKILL` hoặc `_KNOWLEDGE` được xác lập bất biến dựa trên thuộc tính `skill_type` trong cơ sở dữ liệu ESCO gốc, không phụ thuộc vào suy diễn của LLM.

### Giai đoạn 7: Đồ thị Tri thức Neo4j & Quy tắc Cypher (Inference Rules R1 - R4)
* Dữ liệu được nạp tự động lên cơ sở dữ liệu đồ thị Neo4j Aura qua các câu lệnh Batch Unwind Cypher.
* Thực thi 4 quy tắc suy diễn hình thức độc lập:
  * **R1 (Tiering)**: Phân tầng năng lực Primary vs Secondary.
  * **R2 (Coverage)**: Tính tỷ lệ đáp ứng của CTĐT đối với 30 vị trí việc làm trọng điểm của ESCO.
  * **R3 (Gap)**: Truy vấn danh mục các kỹ năng thiết yếu thị trường cần nhưng CTĐT chưa cung cấp.
  * **R4 (Soundness)**: Kiểm tra ràng buộc không có cặp node nào tồn tại mâu thuẫn song song.

---

## 3. BẢNG CẤU HÌNH MÔ HÌNH VÀ SIÊU THAM SỐ HỆ THỐNG

| Tham số / Cấu hình | Giá trị thiết lập | Mô tả chức năng & Vai trò |
| :--- | :--- | :--- |
| **Model LLM Verification** | `gemini-3.1-flash-lite` | Mô hình LLM đóng vai trò Giám khảo (LLM Judge) |
| **LLM Temperature** | `0.0` | Đảm bảo tính tất định và khả năng tái lập kết quả |
| **OCR Tool** | `MinerU v0.8.x` | Bóc tách văn bản thô từ file đề cương PDF scan |
| **Embedding Model** | `paraphrase-multilingual-mpnet-base-v2` | Sinh véc-tơ ngữ nghĩa đa ngữ 768 chiều cho FAISS |
| **Reranker Model** | `nurlanm/UniSkill_Bert` | Cross-Encoder đối sánh cặp văn bản chuyên ngành kỹ năng |
| **Domain Gate Threshold ($\tau_{\text{gate}}$)** | `0.55` | Ngưỡng Cosine lọc bỏ các môn ngoài ngành CNTT |
| **Retrieval Top-K** | `50` ứng viên / kênh | Số lượng ứng viên trích xuất từ BM25 và FAISS |
| **RRF Parameter ($K_{\text{rrf}}$)** | `60` | Hằng số làm mượt xếp hạng dung hợp RRF |
| **Rerank Top-K** | `100` ứng viên | Số lượng ứng viên tối đa chuyển lên Cross-Encoder |
| **Rerank Weight ($w_{\text{rerank}}$)** | `0.8` | Trọng số điểm Cross-Encoder trong điểm tổng hợp |
| **RRF Weight ($w_{\text{rrf}}$)** | `0.2` | Trọng số điểm xếp hạng RRF trong điểm tổng hợp |
| **Ngưỡng Skill Primary** | `0.90` | Ngưỡng điểm chấp thuận tự động kỹ năng mức cốt lõi |
| **Ngưỡng Skill Secondary** | `0.82` | Ngưỡng điểm chấp thuận kỹ năng mức bổ trợ |
| **Ngưỡng Knowledge Primary**| `0.87` | Ngưỡng điểm chấp thuận kiến thức mức cốt lõi |
| **Ngưỡng Knowledge Secondary**| `0.75` | Ngưỡng điểm chấp thuận kiến thức mức bổ trợ |
| **Hard Cap: Specialized** | Skill: 15 / Knowledge: 10 | Giới hạn tối đa số cạnh cho môn chuyên ngành sâu |
| **Hard Cap: Core** | Skill: 10 / Knowledge: 10 | Giới hạn tối đa số cạnh cho môn cơ sở ngành |
| **Hard Cap: Foundational** | Skill: 5 / Knowledge: 8 | Giới hạn tối đa số cạnh cho môn cơ sở toán/tin |
| **Hard Cap: Capstone** | 20 skills (ngưỡng 0.740) | Giới hạn mở rộng cho đồ án tốt nghiệp/thực tập |
| **Trọng số Minh chứng: CLO** | `1.0` | Hệ số ưu tiên của văn bản chuẩn đầu ra |
| **Trọng số Minh chứng: Mục tiêu**| `1.2` | Hệ số ưu tiên của văn bản mục tiêu học phần |
| **Trọng số Minh chứng: Bài học** | `0.7` (Full) / `0.3` (Title) | Hệ số ưu tiên của nội dung bài giảng chi tiết |

---

## 4. TỔNG HỢP CÁC SỐ LƯỢNG CHỈ SỐ ĐỊNH LƯỢNG

### 4.1 Phễu dữ liệu Chương trình đào tạo & Đề cương
* **Tổng số học phần trong khung CTĐT HTTT**: **117 môn học**
* **Số nhóm học phần phân loại**: **39 nhóm kiến thức**
* **Số môn có đề cương chi tiết đầy đủ**: **60 môn ($51.3\%$)**
* **Số môn thiếu đề cương (GDTC, GDQP, Ngoại ngữ)**: **57 môn ($48.7\%$)**
* **Số môn vượt Cổng lọc Miền ($\tau=0.55$) vào Pipeline**: **52 môn ($44.4\%$)**
  * *Môn Chuyên ngành & Cơ sở ngành IT/SC*: 41 môn ($100\%$ môn IT đạt chuẩn)
  * *Môn Cơ sở Toán - Tin - Phương pháp*: 11 môn (Toán rời rạc, Xác suất, NCKH...)
* **Số môn bị Cổng lọc chặn tự động (ngoài ngành)**: **8 môn** (`BM6001`, `BS6050`, `LP6010`, `LP6021`, `LP6022`, `LP6025`, `LP6026`, `LP6027`)

---

### 4.2 Thống kê Quy mô Đồ thị Tri thức trên Neo4j Aura

| Phân tầng Đồ thị | Nhãn Node / Kiểu Cạnh | Số lượng | Đơn vị tính |
| :--- | :--- | :---: | :--- |
| **1. Khung CTĐT** | `:ChuongTrinhDaoTao` (Program) | 1 | node |
| | `:NhomHocPhan` (CourseGroup) | 39 | nodes |
| | `:HocPhan` (Course) | 117 | nodes |
| **2. Nội dung Sư phạm**| `:Bai` (Lesson) | 699 | nodes |
| | `:CLO` (Course Learning Outcome) | 159 | nodes |
| | `:MucTieuHocPhan` (CourseObjective) | 102 | nodes |
| **3. Minh chứng Vi mô**| `:ConceptTag` (Khái niệm kỹ thuật) | 1,602 | nodes |
| | `HAS_CONCEPT` (Môn học -> Khái niệm) | 2,087 | triples |
| | `EVIDENCE_FOR` (Khái niệm -> ESCO) | 13,111 | triples |
| **4. Quan hệ Học vụ** | `HAS_COURSE` (CTĐT -> Môn) | 117 | triples |
| | `BELONGS_TO` (Môn -> Nhóm) | 117 | triples |
| | `HAS_LESSON` (Môn -> Bài) | 699 | triples |
| | `HAS_CLO` (Môn -> CLO) | 159 | triples |
| | `HAS_OBJECTIVE` (Môn -> Mục tiêu) | 102 | triples |
| | `TIEN_QUYET` (Ràng buộc tiên quyết) | 54 | triples |
| | `HOC_TRUOC` (Ràng buộc học trước) | 42 | triples |
| **5. Bản thể học ESCO**| `:KyNangESCO` (Kỹ năng được đáp ứng) | 310 | nodes |
| | `:KyNangESCO` (Kỹ năng khoảng trống R3) | 382 | nodes |
| | `:NgheNghiepESCO` (Vị trí việc làm đích) | 30 | nodes |
| | `REQUIRES_ESSENTIAL` (Nghề -> Kỹ năng bắt buộc)| 846 | relationships |
| | `REQUIRES_OPTIONAL` (Nghề -> Kỹ năng tùy chọn) | 1,590 | relationships |
| **6. Cạnh Chuẩn tắc** | `TEACHES_SKILL` (Kỹ năng cốt lõi - Primary) | 283 | relationships |
| | `TEACHES_KNOWLEDGE` (Kiến thức cốt lõi - Primary)| 225 | relationships |
| | `SUPPORTS_SKILL` (Kỹ năng bổ trợ - Secondary) | 11 | relationships |
| | `SUPPORTS_KNOWLEDGE` (Kiến thức bổ trợ - Secondary)| 271 | relationships |
| | **Tổng Cạnh Ánh xạ Chuẩn tắc ($T_{\text{canonical}}$)**| **790** | **relationships** |
| | *(Xung đột triệt tiêu qua Pillar 1)* | *(54)* | *(cạnh trùng lặp)* |
| **TỔNG THỂ GRAPH** | **TỔNG SỐ NÚT TRÊN NEO4J (FULL GRAPH)** | **3,441** | **nodes** |
| | **Nút đồ thị con hoạt động (Active Sub-graph)** | **3,059** | **nodes** |
| | **TỔNG SỐ QUAN HỆ (RELATIONSHIPS)** | **19,779** | **relationships** |

---

### 4.3 Thẩm định Chuyên gia & Độ tin cậy Tập mẫu Gold Standard
* **Tập mẫu Benchmark**: Gồm **10 học phần đại diện** bao quát đầy đủ các khối kiến thức:
  * 1 Môn Chuyên ngành mới: `IT6218` (Hệ quản trị CSDL).
  * 5 Môn Cơ sở ngành: `SC6013`, `SC6200`, `IT6204`, `SC6229`, `SC6241`.
  * 3 Môn Đại cương / Toán - Tin: `SC6206`, `BS6019_BS`, `BS6042_BS`.
  * 1 Môn Chuyên ngành phân tích: `SC6237` (Phân tích dữ liệu lớn).
* **Quy mô mẫu**: **233 cặp liên kết ứng viên** (Candidate triples).
* **Đánh giá mù độc lập**: 02 Chuyên gia độc lập đánh giá mù không thấy kết quả của nhau.
* **Độ đồng thuận thô (Raw Agreement)**: **$83.26\%$** (194/233 mẫu đạt sự nhất trí tuyệt đối ngay từ vòng 1).
* **Hệ số Cohen's Kappa ($\kappa$)**: **$0.6440$** (đạt mức *Substantial Agreement* theo thang đo chuẩn Landis & Koch).
* **Phân xử trọng tài (Adjudication)**: 39 trường hợp bất đồng được phân xử độc lập dựa trên hồ sơ kiểm toán đề cương chi tiết.
* **Phân bố nhãn Gold cuối cùng**:
  * Nhãn Đúng (`Positives = 1`): **134 mẫu ($57.51\%$)**
  * Nhãn Sai (`Negatives = 0`): **99 mẫu ($42.49\%$)**

---

### 4.4 So sánh Hiệu năng Thực nghiệm qua 3 Chế độ (Baseline vs Balanced vs Strict)

| Chỉ số đánh giá | (1) Baseline (Micro-Evidence) | (2) Balanced (Hierarchical Context) | (3) Strict Mode (Nghiêm ngặt) | Đánh giá xu hướng kỹ thuật |
| :--- | :---: | :---: | :---: | :--- |
| **True Positives (TP)** | 47 | **101** | 78 | Khắc phục triệt để hiện tượng bỏ sót của Baseline |
| **False Positives (FP)** | 5 | 30 | **13** | **Giảm 56.7% FP** so với bản cân bằng (30 $\rightarrow$ 13) |
| **False Negatives (FN)**| 87 | **33** | 56 | Giảm từ chối quá mức |
| **True Negatives (TN)** | 94 | 69 | **86** | Khả năng loại trừ đạt độ chính xác cao |
| **Precision (Độ chính xác)** | 90.38% | 77.10% | **85.71%** | **Tăng vọt +8.61%**, đạt mức độ tin cậy học thuật cao |
| **Recall (Độ bao phủ)** | 35.07% | **75.37%** | 58.21% | Cao vượt trội so với Baseline (35.07%) |
| **F1-Score** | 50.54% | **76.23%** | 69.33% | Cả 2 bản đều vượt xa Baseline (+19% đến +26%) |
| **Accuracy** | 60.52% | **72.96%** | 70.39% | Duy trì trên 70% |

#### Bảng chi tiết 10 học phần dưới Chế độ Nghiêm ngặt (Strict Mode):
* **4 môn đạt Precision $100.00\%$ tuyệt đối**: `SC6206` (Cơ sở dữ liệu), `SC6013` (Quản lý dự án CNTT), `SC6200` (Mã hóa an toàn), `BS6042_BS` (Xác suất thống kê).
* **Môn chuyên ngành mới `IT6218`**: Đạt hiệu năng lý tưởng: **Precision = 85.71%**, **Recall = 85.71%**, **F1-Score = 85.71%** (12 TP, 2 FP, 2 FN, 16 TN).
* **Môn `SC6241` (Kiểm thử phần mềm)**: FP giảm từ 9 xuống 5, Precision tăng từ 50.0% lên **61.54%** (F1 = 69.6%).

---

### 4.5 Thống kê Độ phủ & Khoảng trống trên 30 Nghề nghiệp ESCO
* **Độ phủ trung bình toàn bộ 30 nghề IT trọng điểm**: **$52.6\%$** (đáp ứng trung bình $14.7 / 28.2$ kỹ năng thiết yếu mỗi nghề).
* **Tỷ lệ nghề có độ phủ cao ($\ge 70\%$)**: 3/30 nghề.
* **Tỷ lệ nghề có độ phủ khá ($\ge 50\%$)**: 19/30 nghề ($63.3\%$).
* **Tỷ lệ nghề thiếu hụt kỹ năng ($< 50\%$)**: 11/30 nghề ($36.7\%$).

| Xếp hạng | Tên Vị trí Việc làm ESCO | Kỹ năng Thiết yếu | Kỹ năng Đáp ứng | Độ phủ ($Cov$) | Khoảng trống ($Gap$) |
| :---: | :--- | :---: | :---: | :---: | :---: |
| **Top 1** | Software/System Tester | 15 | 11 | **73.3%** | 4 |
| **Top 2** | User Interface Developer | 17 | 12 | **70.6%** | 5 |
| **Top 3** | Database Designer | 27 | 19 | **70.4%** | 8 |
| **Top 4** | Data Analyst | 36 | 25 | **69.4%** | 11 |
| **Top 5** | Software Analyst | 19 | 13 | **68.4%** | 6 |
| ... | ... | ... | ... | ... | ... |
| **Bottom 5** | Chief ICT Security Officer (CISO) | 47 | 19 | **40.4%** | 28 |
| **Bottom 4** | Webmaster | 23 | 9 | **39.1%** | 14 |
| **Bottom 3** | ICT Auditor Manager | 19 | 6 | **31.6%** | 13 |
| **Bottom 2** | ICT Help Desk Agent | 20 | 6 | **30.0%** | 14 |
| **Bottom 1** | Cloud Engineer | 25 | 4 | **16.0%** | 21 |

---

## 5. CÁC ĐIỂM QUAN TRỌNG VÀ CHỐT CHẶN BẢO VỆ CỦA LUỒNG (CRITICAL GUARDRAILS)

### 1. Cơ chế Kháng Ảo giác Đa tầng (Multi-tier Anti-Hallucination)
- **Không sinh cạnh tự do**: LLM không bao giờ được phép tự do "suy diễn" tạo liên kết từ khoảng trống. Toàn bộ ứng viên bắt buộc phải xuất phát từ tập từ khóa trích xuất, vượt qua hai kênh tìm kiếm độc lập BM25 và FAISS, và lọt vào Top-100 của Cross-Encoder UniSkill.
- **Ràng buộc Trích dẫn Bắt buộc (Compulsory Quoting Rule)**: Tại Layer 05, một phán quyết `is_taught = true` chỉ được công nhận là `ACCEPT` khi và chỉ khi LLM trích xuất được một câu trích dẫn nguyên văn liên tục (*contiguous quote* $\ge 10$ ký tự) khớp chính xác $100\%$ với văn bản trong đơn vị minh chứng gốc (`CLO`, `MUC_TIEU`, hoặc `BAI_HOC`). Nếu LLM diễn giải lại (paraphrase) hoặc trích dẫn sai, hệ thống tự động giáng cấp xuống trạng thái `REVIEW`.

### 2. Dấu vết Minh chứng Vi mô (Micro-Provenance & Explainability)
- Không có bất kỳ cạnh tri thức nào trên Đồ thị Tri thức tồn tại dưới dạng "hộp đen".
- Mọi cạnh `TEACHES_*` hoặc `SUPPORTS_*` đều có khả năng truy vết ngược dòng thông qua đường đi:
  $$\text{HocPhan} \xrightarrow{\text{HAS\_CONCEPT}} \text{ConceptTag} \xrightarrow{\text{EVIDENCE\_FOR}} \text{KyNangESCO}$$
- Cho phép người kiểm định truy vấn chính xác bài học số mấy, tiết thứ bao nhiêu trong đề cương đã hình thành nên kỹ năng đó.

### 3. Khử Mâu thuẫn Bản thể học (Pillar 1 Disambiguation)
- Triệt tiêu hoàn toàn hiện tượng một học phần vừa dạy chính (`TEACHES`) vừa dạy bổ trợ (`SUPPORTS`) cùng một kỹ năng.
- Bảo vệ tính toàn vẹn của từ điển chuẩn ESCO: Một khái niệm là Kỹ năng (`skill`) hay Kiến thức (`knowledge`) do Ủy ban Châu Âu quy định bất biến trong tệp danh mục, hệ thống ngăn chặn triệt để việc LLM tự ý hoán đổi bản chất ngữ nghĩa.

### 4. Giải quyết "Mù ngữ cảnh" bằng Hierarchical Context (Measure 3)
- Đưa tên môn học, loại môn (`Specialized`/`Core`/`Foundational`) và toàn bộ mạng lưới chuẩn đầu ra CLO vào prompt kiểm chứng.
- Giúp LLM hiểu được mục tiêu sư phạm cấp vĩ mô, biến bước nhảy vọt Recall từ $35.07\%$ lên $75.37\%$ (+40.30%), xóa bỏ $62.1\%$ số lỗi bỏ sót của mô hình cũ.

### 5. Kiểm soát Biên giới Học phần & Chống Năng lực Bao trùm (Anti-Umbrella)
- Thiết lập ranh giới học thuật rõ ràng: Ngăn chặn môn học nhận vơ các năng lực thuộc môn khác hoặc các năng lực quá rộng lớn mà đề cương chỉ nhắc thoáng qua.
- Đây chính là chìa khóa kỹ thuật giúp đẩy **Precision từ 77.10% lên 85.71%**, giảm thiểu $56.7\%$ số lượng False Positives.

### 6. Khép kín Suy diễn bằng Logic Cypher (Closed-world Graph Logic)
- Các phép tính toán độ phủ nghề nghiệp ($R2$) và khoảng trống kỹ năng ($R3$) được thực thi trực tiếp bằng ngôn ngữ truy vấn đồ thị Cypher trên Neo4j.
- Điều này tách bạch hoàn toàn khâu tính toán số liệu ra khỏi LLM, loại bỏ hoàn toàn nguy cơ sai số số học do mô hình ngôn ngữ sinh ra.
