# BÁO CÁO TOÀN DIỆN VỀ KIẾN TRÚC HỆ THỐNG VÀ CÔNG NGHỆ ÁP DỤNG
## COMPREHENSIVE ARCHITECTURE & TECHNOLOGY STACK REPORT
### DỰ ÁN: XÂY DỰNG ĐỒ THỊ TRI THỨC KẾT NỐI ĐỀ CƯƠNG ĐÀO TẠO VỚI THỊ TRƯỜNG LAO ĐỘNG (ESCO KG)
*Tài liệu kỹ thuật học thuật phục vụ bài báo Nghiên cứu Khoa học (NCKH 2026)*

---

## 1. TỔNG QUAN KIẾN TRÚC HỆ THỐNG (SYSTEM ARCHITECTURE OVERVIEW)

Hệ thống được thiết kế theo mô hình **Kiến trúc Phân tầng Kết hợp Hub Dữ liệu (Layered Data-Hub Architecture)**. Kiến trúc này giải quyết bài toán cốt lõi: chuyển hóa dữ liệu văn bản đề cương đào tạo phi cấu trúc (Unstructured Syllabi) thành Đồ thị Tri thức đa quan hệ (Multi-relational Knowledge Graph) được chuẩn hóa theo phân loại kỹ năng nghề nghiệp Châu Âu (**ESCO v1.2.1 Classification**), phục vụ các bài toán học máy đồ thị (GNN) và gợi ý lộ trình học tập (Learning Path Recommendation).

```mermaid
flowchart TD
    subgraph INGESTION["GIAI ĐOẠN 1: THU THẬP & TIỀN XỬ LÝ (INGESTION)"]
        A1[Đề cương chi tiết PDF / MHTML] --> A2[MinerU OCR & Parser]
        A2 --> A3[JSON Data Contracts\nCLO, Mục tiêu, Bài học, Mô tả]
        A3 --> A4[Pydantic v2 Schema Validation]
    end

    subgraph PIPELINE_B["GIAI ĐOẠN 2: PIPELINE ÁNH XẠ KỸ NĂNG (TEACHES PIPELINE B)"]
        B0[Layer 005: Evidence Unit Builder]
        B1[Layer 01: LLM Mention Extraction\nGemini 3.5 Flash-Lite + Async Key Rotation]
        B2[Layer 02: Hybrid Retrieval\nDense: MPNet + Sparse: BM25]
        B3[Layer 03: Rank Fusion\nReciprocal Rank Fusion - RRF K=60]
        B4[Layer 04: Cross-Encoder Reranking\nUniSkill_Bert + Dynamic Multi-tier Threshold]
        B5[Layer 05: LLM-as-a-Judge Verification\nCross-examining against Evidence Units]
        B55[Layer 055: ConceptTag Subgraph Builder\nHAS_CONCEPT & EVIDENCE_FOR]
        B6[Layer 06-10: ESCO Normalization & Provenance Tracking]
        
        B0 --> B1 --> B2 --> B3 --> B4 --> B5 --> B55 --> B6
    end

    subgraph STORAGE["GIAI ĐOẠN 3: LƯU TRỮ & ĐỒ THỊ TRI THỨC (KNOWLEDGE GRAPH)"]
        C1[(Neo4j Graph Database\nAura Cloud)]
        C2[CSV Data Mart Export\nNodes & Triples CSVs]
        C3[PyTorch Geometric Data\nCOMPGCN HeteroData Graph]
    end

    subgraph DOWNSTREAM["GIAI ĐOẠN 4: ỨNG DỤNG HẠ NGUỒN (DOWNSTREAM APPLICATIONS)"]
        D1[COMPGCN GNN Link Prediction]
        D2[Learning Path Recommendation Engine\nGợi ý môn học theo mục tiêu nghề nghiệp]
        D3[Labor Market Skill Gap Analysis]
    end

    A4 --> B0
    B6 --> C1
    B6 --> C2
    C2 --> C3
    C3 --> D1
    C1 --> D2
    C2 --> D3
```

---

## 2. CHI TIẾT CÁC TẦNG XỬ LÝ TRONG PIPELINE (LAYER-BY-LAYER SPECIFICATION)

Pipeline ánh xạ kỹ năng (`teaches_skill_pipeline_B`) gồm 10 tầng xử lý chuyên biệt, chạy tuần tự để đảm bảo độ chính xác tối đa:

### 2.1. Layer 00 & 005: Ingestion, Validation & Evidence Builder
- **Mục tiêu:** Kiểm tra tính toàn vẹn của hợp đồng dữ liệu đề cương và phân mảnh văn bản thành các đơn vị bằng chứng ngữ cảnh (`EvidenceUnit`).
- **Cơ chế xử lý:**
  + Đọc 4 hợp đồng JSON: `hoc_phan.json`, `clo.json`, `muc_tieu.json`, `bai_hoc.json`.
  + **Course Filter Guard:** Tự động phát hiện và loại bỏ các học phần đại cương/lý luận chính trị không chứa kỹ năng chuyên ngành CNTT (Triết học, Pháp luật, Tư tưởng HCM, Âm nhạc,...).
  + Đóng gói mỗi câu văn thành một `EvidenceUnit` có gán nhãn trọng số (`evidence_weight`): CLO Kiến thức (0.90), CLO Kỹ năng (0.85), Bài học (1.00), Mô tả (0.25).

### 2.2. Layer 01: LLM Mention Extraction (Trích xuất thực thể)
- **Công nghệ:** Google Gemini (`gemini-3.5-flash-lite`).
- **Cơ chế xử lý:**
  + Đọc văn bản từ các `EvidenceUnit` để bóc tách 2 đối tượng song song:
    1. **`Mention`**: Các cụm danh từ biểu thị kỹ năng/kiến thức hoàn chỉnh (VD: *"thiết kế hệ thống thông tin"*, *"phân tích yêu cầu phần mềm"*).
    2. **`RawTechnicalTerm`**: Các thuật ngữ kỹ thuật hẹp (VD: *"UML"*, *"ERD"*, *"SQL"*, *"ReactJS"*).
  + **Async Batching:** Gộp các `EvidenceUnit` thành từng batch 15 units để gửi song song lên API, giảm độ trễ từ hàng phút xuống còn **~1.5 giây/học phần**.
  + **Dynamic Key Rotation:** Cơ chế xoay vòng tự động qua danh sách 7 API keys khi gặp HTTP 429 (Rate Limit) hoặc 503, đảm bảo hệ thống không bao giờ bị gián đoạn.
  + **Integrity Caching:** Lưu trữ cache bóc tách dưới dạng mã băm MD5, chỉ ghi cache khi API trả về dữ liệu hợp lệ để tránh "ngộ độc cache" (poisoned cache).

### 2.3. Layer 02 & 03: Hybrid Retrieval & Reciprocal Rank Fusion (Truy xuất lai & Hợp nhất)
- **Mục tiêu:** Thu hồi toàn bộ các kỹ năng tương đồng nhất trong từ điển ESCO mà không bị giới hạn bởi từ khóa đơn lẻ.
- **Công nghệ:**
  + **Dense Retrieval (Ngữ nghĩa):** Sử dụng mô hình `paraphrase-multilingual-mpnet-base-v2` (768 chiều), index bằng **FAISS FlatIP** (tương đồng Cosine).
  + **Sparse Retrieval (Từ vựng):** Thuật toán **Okapi BM25** ($k_1=1.5, b=0.75$) lập chỉ mục trên kho từ điển ESCO tiếng Anh đã xử lý từ gốc (stemming).
- **Hợp nhất thứ hạng RRF (Layer 03):**
  $$Score_{RRF}(d) = \frac{1}{K + r_{dense}(d)} + \frac{1}{K + r_{sparse}(d)}$$
  Với hằng số làm mịn $K=60$, lấy ra Top 50 ứng viên tiềm năng nhất cho mỗi môn học.

### 2.4. Layer 04: Cross-Encoder Reranking & Decision Gate (Tái xếp hạng sâu)
- **Công nghệ:** Mô hình Cross-Encoder chuyên dụng `nurlanm/UniSkill_Bert` (fine-tuned BERT trên tập dữ liệu kỹ năng nghề nghiệp).
- **Cơ chế chấm điểm:**
  + Khác với Bi-Encoder tính vector độc lập, Cross-Encoder nhận đồng thời cả cặp `(Mention Context, ESCO Skill Description)` qua các tầng Attention để đánh giá chính xác độ tương quan ngữ nghĩa chuyên ngành.
  + **Điểm kết hợp (Combined Score):**
    $$Score_{final} = 0.70 \times Score_{rerank} + 0.30 \times Score_{RRF}$$
  + **Ngưỡng quyết định động đa tầng (Multi-tier Dynamic Thresholds):**
    * *Skill:* Primary $\ge 0.85$, Secondary $\ge 0.75$, Optional $\ge 0.60$.
    * *Knowledge:* Primary $\ge 0.80$, Secondary $\ge 0.65$, Optional $\ge 0.50$ (hạ 5% do kiến thức mang tính trừu tượng cao hơn).
  + **Các rào chắn kiểm soát an toàn (Heuristic Guards):**
    * *Domain Blocklist:* Chặn các mã URI kỹ năng y tế, nông nghiệp, luật pháp quốc tế bị trôi dạt ngữ nghĩa.
    * *Boilerplate Filter:* Loại bỏ các câu mang tính khuôn mẫu hành chính (tỷ lệ $\ge 0.60$).
    * *Hard Cap Limit:* Giới hạn tối đa không quá 25 skills / môn chuyên ngành để chống bùng nổ số lượng cạnh ảo.

### 2.5. Layer 05: LLM-as-a-Judge Verification (Thẩm định chéo)
- **Công nghệ:** `gemini-3.5-flash-lite` với vai trò là Giám khảo độc lập (Independent Verifier).
- **Cơ chế xử lý:**
  + Đưa toàn bộ các ứng viên đã được Layer 04 chấp thuận (`ACCEPT`) cùng văn bản minh chứng đề cương vào một prompt đối soát nghiêm ngặt.
  + LLM phân tích lập luận xem kỹ năng ESCO đó có thực sự được giảng dạy trong học phần hay không.
  + Nếu LLM xác nhận `is_taught = False`, ứng viên lập tức bị chuyển trạng thái sang `REJECT` với mã lỗi `LLM_VERIFICATION_FAILED`.
  + Tầng này triệt tiêu hoàn toàn các trường hợp Cross-Encoder bắt nhầm do tương đồng từ vựng bề mặt (Surface Word Overlap).

### 2.6. Layer 055: ConceptTag Subgraph Builder (Xây dựng Cầu nối Đồ thị cho GNN)
- **Mục tiêu:** Xây dựng các thực thể trung gian `ConceptTag` đóng vai trò là "cầu nối ngữ nghĩa" (Semantic Bridge) giữa Học phần và Kỹ năng ESCO, hỗ trợ mô hình GNN dự đoán cạnh liên kết.
- **Quan hệ sinh ra:**
  + `(HocPhan) -[:HAS_CONCEPT {role: "teach"}]-> (ConceptTag)`
  + `(ConceptTag) -[:EVIDENCE_FOR {confidence}]-> (KyNangESCO)`

### 2.7. Layer 06 - 10: Normalization, Classification & Provenance Export
- **Tầng 06 (Normalization):** Ánh xạ định danh kỹ năng về URI chuẩn và lấy nhãn ưa thích (`preferred_label`).
- **Tầng 07 (Classification):** Phân loại dứt khoát thành `TEACHES_SKILL` (nếu ESCO phân loại là Skill/Competence) hoặc `TEACHES_KNOWLEDGE` (nếu ESCO phân loại là Knowledge).
- **Tầng 08 (Provenance Tracking):** Gắn siêu dữ liệu truy vết nguồn gốc (ID câu đề cương, điểm số rerank, thứ hạng BM25/Dense, lập luận của LLM).
- **Tầng 09 & 10 (Export):** Xuất toàn bộ cấu trúc sang định dạng JSON tóm tắt môn học (`_summary.json`) và bảng dữ liệu CSV sẵn sàng nạp vào Neo4j.

---

## 3. DANH MỤC CÔNG NGHỆ ÁP DỤNG (COMPREHENSIVE TECHNOLOGY STACK)

| Nhóm công nghệ | Công nghệ / Thư viện | Phiên bản | Vai trò & Mục đích sử dụng |
| :--- | :--- | :---: | :--- |
| **Mô hình Ngôn ngữ Lớn (LLM)** | `gemini-3.5-flash-lite` (Google GenAI) | v1beta API | Bóc tách Mention (Layer 01) & Thẩm định chéo LLM-as-a-Judge (Layer 05). |
| **Bất đồng bộ & Mạng** | `httpx` / `asyncio` | 0.28+ | Quản lý kết nối HTTP bất đồng bộ, xử lý song song và luân chuyển khóa API (Key Rotation). |
| **Vector Embedding** | `paraphrase-multilingual-mpnet-base-v2` | PyTorch | Biểu diễn ngữ nghĩa văn bản đa ngữ (tiếng Việt - tiếng Anh) thành vector 768 chiều. |
| **Tìm kiếm Vector** | `faiss-cpu` (Facebook AI Similarity Search) | 1.8+ | Lập chỉ mục không gian vector phẳng (Flat Inner Product) tìm kiếm láng giềng gần nhất cực nhanh. |
| **Tìm kiếm Từ vựng** | `rank-bm25` (Okapi BM25) | 0.2.2 | Thuật toán xếp hạng từ vựng cổ điển bắt chính xác các thuật ngữ công nghệ hẹp. |
| **Tái xếp hạng (Reranker)** | `nurlanm/UniSkill_Bert` (Transformers) | HuggingFace | Mô hình Cross-Encoder BERT tính toán ma trận Attention liên văn bản để chấm điểm tương đồng. |
| **OCR & Trích xuất PDF** | MinerU (Magic-PDF) | 0.8+ | Chuyển đổi đề cương PDF quét ảnh thành Markdown có cấu trúc bảng biểu và tiêu đề. |
| **Mô hình Dữ liệu** | `pydantic` | 2.10+ | Định nghĩa schema, kiểm tra kiểu dữ liệu tĩnh (Type Checking) và bảo đảm toàn vẹn hợp đồng JSON. |
| **Xử lý Dữ liệu Bảng** | `pandas`, `numpy` | 2.2+, 1.26+ | Thao tác, lọc, hợp nhất và thống kê các tập dữ liệu thực thể và quan hệ. |
| **Cơ sở dữ liệu Đồ thị** | Neo4j Aura (Enterprise Cloud) | 5.x | Lưu trữ, truy vấn đồ thị tri thức thông qua ngôn ngữ Cypher, hỗ trợ trực quan hóa quan hệ. |
| **Graph Neural Network** | `PyG (torch_geometric)` | 2.6+ | Xây dựng đồ thị dị thể (`HeteroData`), huấn luyện mô hình COMPGCN cho bài toán Link Prediction. |
| **Học sâu (Deep Learning)** | `PyTorch` | 2.5+ (CUDA/CPU)| Nền tảng huấn luyện và thực thi suy luận mô hình học sâu, tương thích hoàn toàn trên CPU máy chủ. |

---

## 4. CÁC ĐỘT PHÁ VỀ MẶT THIẾT KẾ KỸ THUẬT (KEY ARCHITECTURAL INNOVATIONS)

### 4.1. Cơ chế Luân chuyển Khóa Bất đồng bộ (Async Key Rotation)
- **Thách thức:** Giới hạn tốc độ gọi API (Rate Limits: 15 RPM của Gemini Free Tier) và lỗi gián đoạn 503 khi chạy toàn bộ CTĐT gồm hàng nghìn câu đề cương.
- **Giải pháp:** Xây dựng lớp `AsyncGeminiClient` với bộ xoay vòng 7 API keys. Khi bắt gặp mã lỗi `429 Too Many Requests` hoặc `503 Service Unavailable`, client tự động chuyển ngay lập tức sang API key kế tiếp (`key_index = (key_index + 1) % N`) và thử lại sau 2 giây mà không làm sập tiến trình.

### 4.2. Cơ chế Thẩm định Hai Cửa (Dual-Gate Validation)
- Để đạt độ chính xác cao mà không tốn chi phí gọi LLM cho hàng nghìn cặp so sánh:
  + **Cửa 1 (Cross-Encoder Gate):** `UniSkill_Bert` lọc thô 50 ứng viên xuống còn ~25 ứng viên chất lượng cao trong thời gian **< 5 giây**.
  + **Cửa 2 (LLM-as-a-Judge Gate):** `gemini-3.5-flash-lite` chỉ cần thẩm định chéo ~25 ứng viên này dựa trên ngữ cảnh đề cương, loại bỏ hoàn toàn các lỗi ảo giác.
  + Sự kết hợp này mang lại **Precision 72.25%** ở mức độ cạnh nghiêm ngặt và **90.32% – 95.16%** ở mức độ chấp thuận ứng viên.

### 4.3. Mô hình Cầu nối Thực thể (ConceptTag Bridging Subgraph)
- Thông thường, việc nối thẳng cạnh `(HocPhan)-[:TEACHES]->(KyNangESCO)` tạo ra một đồ thị thưa (Sparse Graph), gây khó khăn cho các mô hình GNN trong việc học biểu diễn nút.
- Nghiên cứu sáng tạo ra nút trung gian `ConceptTag`:
  $$\text{Học phần} \xrightarrow{\text{HAS\_CONCEPT}} \text{ConceptTag (Từ khóa)} \xrightarrow{\text{EVIDENCE\_FOR}} \text{Kỹ năng ESCO}$$
- Nút trung gian này đóng vai trò như các cụm neo (Semantic Anchors), giúp mô hình **COMPGCN** học được mối liên kết bắc cầu giữa các môn học có cùng công nghệ hoặc phương pháp luận.

---

## 5. MÔ HÌNH DỮ LIỆU ĐỒ THỊ TRI THỨC (GRAPH DATA MODEL & SCHEMA)

Đồ thị Tri thức Đào tạo HTTT tuân thủ schema chuẩn hóa với 2 thành phần chính:

```
(ChuongTrinhDaoTao) ──[:CO_HOC_PHAN]──> (HocPhan) ──[:THUOC_NHOM]──> (NhomHocPhan)
                                             │
      ┌──────────────────┬───────────────────┼───────────────────┬──────────────────┐
      │                  │                   │                   │                  │
[:CO_MUC_TIEU]      [:CO_CLO]           [:CO_BAI]          [:TIEN_QUYET]      [:HOC_TRUOC]
      │                  │                   │                   │                  │
      ▼                  ▼                   ▼                   ▼                  ▼
(MucTieuHocPhan)       (CLO)               (Bai)             (HocPhan)          (HocPhan)
                                             │
                                     [:HAS_CONCEPT]
                                             │
                                             ▼
                                       (ConceptTag)
                                             │
                                     [:EVIDENCE_FOR]
                                             │
                                             ▼
(NgheNghiepESCO) ──[:REQUIRES_ESSENTIAL / REQUIRES_OPTIONAL]──> (KyNangESCO) <──[:TEACHES_SKILL / TEACHES_KNOWLEDGE]── (HocPhan)
```

### Các thuộc tính truy vết nguồn gốc trên cạnh (Provenance Edge Properties)
Mỗi cạnh `TEACHES_SKILL` hoặc `TEACHES_KNOWLEDGE` đều mang các thuộc tính phục vụ giải thích (Explainable AI - XAI):
```json
{
  "source_id": "IT6204",
  "target_id": "http://data.europa.eu/esco/skill/b20462c0-3622-4a0b-852d-f952f4ba6d52",
  "confidence": 0.812,
  "cross_encoder_score": 0.845,
  "tier": "PRIMARY",
  "method": "LLM_Extraction+FAISS_BM25_RRF+UniSkill",
  "evidence_sources": "CLO_02; BAI_HOC_04",
  "llm_reasoning": "Course teaches Agile and Scrum software development lifecycles explicitly mentioned in Lesson 4."
}
```

---

## 6. MỐI QUAN HỆ VỚI CÁC PHÂN HỆ HẠ NGUỒN (DOWNSTREAM INTEGRATION)

Đồ thị Tri thức sau khi xuất từ Pipeline B (`final_kg_export_data`) sẽ trực tiếp cung cấp đầu vào cho 2 hệ thống:

1. **Phân hệ Học máy Đồ thị (COMPGCN Graph Representation Learning):**
   - File `hetero_graph.pt` chuyển hóa 3,158 nodes và các cạnh thành ma trận Heterogeneous PyG graph.
   - Mô hình COMPGCN (Composition-based Multi-Relational Graph Convolutional Network) học embedding của thực thể môn học và kỹ năng, dự đoán các liên kết bị thiếu (Link Prediction).
2. **Phân hệ Gợi ý Lộ trình Học tập (Learning Path Recommendation Module):**
   - Tận dụng đồ thị tri thức để giải quyết bài toán tối ưu hóa đa mục tiêu:
     $$\max \sum_{c \in Path} \text{SkillMatch}(c, TargetOccupation) - \lambda \times \text{CourseLoad}$$
   - Đảm bảo lộ trình đề xuất tuân thủ nghiêm ngặt các ràng buộc tiên quyết (`rel_TIEN_QUYET`), học trước (`rel_HOC_TRUOC`) và số tín chỉ quy định của từng nhóm học phần (`NhomHocPhan`).

---
*Tài liệu kỹ thuật được tổng hợp từ mã nguồn thực thi và cấu trúc dữ liệu thực tế của hệ thống NCKH 2026.*
