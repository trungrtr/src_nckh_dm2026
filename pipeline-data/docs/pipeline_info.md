# Thông tin chi tiết Pipeline trích xuất kỹ năng (Dữ liệu cho Mục 4.4)

Dưới đây là toàn bộ thông tin được tổng hợp từ mã nguồn và tài liệu của module `pipeline-data` (đặc biệt là nhánh `teaches_skill_pipeline_B`), được thiết kế để bạn có thể sử dụng ngay làm tư liệu viết bài/luận văn (mục 4.4).

---

## 1. Yêu cầu chung (Cần bạn tự quyết định/bổ sung)
- **Ngôn ngữ và template**: Tùy thuộc vào yêu cầu của hội nghị/trường (Ví dụ: Tiếng Việt/Tiếng Anh, định dạng IEEE, LNCS, v.v.). Giới hạn trang thường từ 10-15 trang cho bài báo.
- **Tên bài/Abstract**: *Đề xuất (có thể tùy chỉnh)*: "Tự động hóa xây dựng Knowledge Graph giáo dục: Trích xuất và ánh xạ kỹ năng từ đề cương học phần theo chuẩn ESCO bằng Mô hình ngôn ngữ lớn (LLM)".
- **Vai trò của mục 4.4**: Nếu 4.1 - 4.3 là tổng quan, thu thập dữ liệu (Giai đoạn 1, 2) và thiết kế Graph, thì **4.4 chính là trái tim của hệ thống (Giai đoạn 3) - Mô hình đường ống (Pipeline) End-to-End trích xuất thực thể, tìm kiếm lai (Hybrid Search) và đối sánh (Mapping) kỹ năng/kiến thức sang từ điển ESCO**. Giai đoạn 4.5 có thể là nạp vào đồ thị Neo4j và đánh giá.

---

## 2. Thông tin kỹ thuật chi tiết

### a. LLM cụ thể đang sử dụng
- **Model**: `gemini-3.1-flash-lite`.
- **Phương thức triển khai**: Gọi qua REST API (không chạy local).
- **Tối ưu hóa API**: Hệ thống tích hợp cơ chế **Async Batching** (nhóm nhiều đoạn text hoặc nhiều ứng viên thành một request để xử lý bất đồng bộ) giúp tăng tốc độ lên mức 10-15 giây/học phần. Tích hợp **Key Rotation** (tự động luân chuyển nhiều API keys) để vượt qua giới hạn Rate Limit.

### b. Loại tài liệu đầu vào
- Các file `JSON` thô (chứa tên bài học, mục tiêu, CLO, mô tả) đã được bóc tách và đóng gói. Dữ liệu gốc ban đầu đến từ **PDF (được OCR qua MinerU)**, các file văn bản có cấu trúc (CTDT) và định dạng lưu web (MHTML). Ngôn ngữ chủ đạo là Tiếng Việt (có dịch qua tiếng Anh).

### c. Graph Schema (Kiến trúc Knowledge Graph)
- **Danh sách Node (Thực thể chính)**: `ChuongTrinhDaoTao`, `NhomHocPhan`, `HocPhan`, `MucTieuHocPhan`, `CLO`, `Bai`, `KyNangESCO`, `NgheNghiepESCO`.
- **Relationship Type chính (Mapping)**: 
  - `(HocPhan)-[:TEACHES_SKILL]->(KyNangESCO)`: Bằng chứng mạnh (dạy trực tiếp kỹ năng).
  - `(HocPhan)-[:TEACHES_KNOWLEDGE]->(KyNangESCO)`: Bằng chứng mạnh (dạy trực tiếp kiến thức).
  - `(HocPhan)-[:SUPPORTS_SKILL]->(KyNangESCO)`: Hỗ trợ kỹ năng (bằng chứng yếu hơn).
  - `(HocPhan)-[:SUPPORTS_KNOWLEDGE]->(KyNangESCO)`: Hỗ trợ kiến thức (bằng chứng yếu hơn).
- **Thuộc tính chính trên cạnh mapping**: `retrieval_score`, `rerank_score`, `validation_confidence`, `evidence_ids[]` (lưu dấu vết truy xuất gốc - Provenance tracking).

### d. Các bước Pipeline thực tế (Layer 0 -> Layer 10)
Hệ thống sử dụng kiến trúc phân tầng (Layered Architecture):
1. **Layer 0 (Ingestion & Filter)**: Nhận dữ liệu JSON. Dùng `Course Filter` lọc bỏ các môn đại cương (Triết học, Ngoại ngữ, Thể chất,...) không có kỹ năng chuyên ngành để tiết kiệm token.
2. **Layer 1 (LLM Extraction)**: Dùng Gemini (Zero-shot, gọi Async Batch) đọc nội dung học phần để bóc tách các "Cụm danh từ" (mentions) đại diện cho kỹ năng.
3. **Layer 2-3 (Hybrid Retrieval)**: Quét hàng ngàn kỹ năng từ ESCO bằng:
   - *Dense Retrieval*: FAISS vector search (`paraphrase-multilingual-mpnet-base-v2`).
   - *Sparse Retrieval*: BM25 keyword search.
   - Trộn xếp hạng kết quả bằng thuật toán **RRF (Reciprocal Rank Fusion)**.
4. **Layer 4 (Cross-Encoder Reranking)**: Dùng `UniSkill_Bert` chấm điểm độ tương đồng trực tiếp giữa từ khóa được LLM rút trích và mô tả của ESCO. Phân loại theo mốc (Threshold) thành ACCEPT hoặc REJECT.
5. **Layer 5 (LLM Verification)**: LLM đóng vai trò "Giám khảo". Những kỹ năng qua cửa ải 4 sẽ bị LLM đọc đối chiếu lại một lần nữa với đề cương gốc để loại bỏ "False Positives" (ảo giác).
6. **Layer 6-10 (Export)**: Chuẩn hóa dữ liệu, gắn trọng số (Evidence weights) dựa trên nguồn gốc (Mục tiêu > Mô tả > CLO) và xuất ra file chuẩn bị nạp vào Graph Database.

---

## 3. Prompts và Ví dụ Output

### Prompt Trích xuất (Layer 1)
```text
You are a skill/knowledge extraction expert for academic course content.

Given the following course content text excerpts, extract all explicit skill and knowledge mentions.
Return ONLY a JSON object containing a "results" array. Each item in the array must have "unit_id" (string) and "mentions" (array of strings).

Rules:
- Extract concrete skills and knowledge topics, not vague descriptions.
- Each mention should be 2-6 words.
- Do not include verbs like "understand", "apply" — only the noun phrases.
- Return empty array [] for "mentions" if no clear skills/knowledge can be identified.

Curriculum excerpts (JSON list):
{batch_json}
```

### Prompt Giám khảo kiểm chứng (Layer 5)
```text
You are an expert curriculum evaluator.

Course Title: {course_title}
Course Content (Evidence):
{course_evidence}

Here are several skills/knowledge topics that might be taught in this course. 
For each one, determine if the course content explicitly teaches or develops it.
Base your decision ONLY on the provided course content and the skill description.

Respond ONLY with a JSON array of objects in this exact format:
[
  {{
    "skill_uri": "...",
    "is_taught": true/false,
    "reasoning": "brief explanation"
  }}
]
```

### Ví dụ JSON Đầu ra thực tế (Layer 5)
```json
[
  {
    "skill_uri": "http://data.europa.eu/esco/skill/a456...",
    "is_taught": true,
    "reasoning": "The course content explicitly mentions covering object-oriented programming concepts and practices in Java."
  },
  {
    "skill_uri": "http://data.europa.eu/esco/skill/b123...",
    "is_taught": false,
    "reasoning": "Database management is not mentioned anywhere in the provided syllabus excerpts."
  }
]
```

---

## 4. Cách xử lý trùng Entity và Kiểm chứng Guardrails
- **Kiểm chứng qua nhiều vòng (Multi-stage filtering)**: Thực thể không được nạp trực tiếp mà phải qua 3 bộ lọc: (1) Trọng số RRF từ FAISS/BM25, (2) Chấm điểm Cross-Encoder (UniSkill), và (3) LLM Verification đánh giá chéo.
- **Guardrails (Rào chắn an toàn)**: 
  - `Domain Block List`: Trực tiếp cấm một số URI ESCO quá chung chung hoặc lỗi.
  - `Course Subject Filter`: Loại bỏ các thuật ngữ dễ nhầm lẫn từ môn Triết, Quân sự,...
  - `Security Drift Guard`: Tránh tình trạng map nhầm các cụm từ an toàn bảo mật chung chung vào các kỹ năng hack/tấn công chuyên sâu.
- **Xử lý trùng**: Ở vòng Post-processing, các kỹ năng được gộp (group) theo `skill_uri`. Trọng số được tính dựa trên số lượng nguồn (CLO, Mục tiêu, Bài học).

---

## 5. Số liệu / Đánh giá
*(Bạn có thể sử dụng các thông số cài đặt này để biện luận cho độ chính xác của mô hình)*
- Ngưỡng chấp nhận khắt khe: 
  - Kỹ năng (Skill): `primary_threshold` = 0.88, `secondary` = 0.80.
  - Kiến thức (Knowledge): `primary_threshold` = 0.85, `secondary` = 0.75.
- Cơ chế phạt (Mismatch penalty = 0.025) cho những module học không khớp hoàn toàn để giảm thiểu sai số (False Positive).

---

## 6. Mô hình luồng dữ liệu (Mermaid Diagram)
Dưới đây là mã để bạn copy vào các công cụ vẽ sơ đồ (như draw.io hoặc mermaid live) để đưa vào tài liệu:

```mermaid
graph TD
    A[Dữ liệu Đề cương học phần JSON] --> B[Layer 0: Ingestion & Course Filter]
    B --> C[Layer 1: LLM Mention Extraction]
    C -->|Bóc tách từ khoá| D[Layer 2-3: Hybrid Retrieval FAISS + BM25]
    D --> E[Layer 4: Cross-Encoder Reranking UniSkill]
    E -->|Lọc ra Candidates tốt nhất| F[Layer 5: LLM Verification Judge]
    F -->|Loại bỏ False Positives| G[Layer 6-10: Post-Processing & Normalization]
    G --> H[Final Export CSV / JSON]
    H --> I[(Neo4j Knowledge Graph)]
```
