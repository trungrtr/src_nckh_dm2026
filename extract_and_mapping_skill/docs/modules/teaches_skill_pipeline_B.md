# Luồng xử lý dữ liệu và Ánh xạ Kỹ năng (Teaches Skill Pipeline)

## 1. Purpose

Luồng xử lý dữ liệu này đóng vai trò tự động hóa quá trình ánh xạ (mapping) thông tin chuyên môn của các học phần với hệ thống từ điển kỹ năng nghề nghiệp chuẩn Châu Âu (ESCO).

- **Input:** Các file cấu trúc JSON (contract) của các môn học được trích xuất từ đề cương (bao gồm Mục tiêu, Chuẩn đầu ra CLO, và các Bài học).
- **Processing:** Sử dụng mô hình xử lý ngôn ngữ tự nhiên (LLM) để bóc tách khái niệm, kết hợp tìm kiếm kết lai (Hybrid Retrieval: BM25 + FAISS), chấm điểm tương đồng bằng CrossEncoder, và kiểm định chéo độ logic bằng LLM.
- **Output:** File `_summary.json`, `_concept_tags.json` và file `.cypher` mô tả các quan hệ đồ thị (`TEACHES_SKILL`, `TEACHES_KNOWLEDGE`, `HAS_CONCEPT`).
- **Main responsibility:** Xây dựng cầu nối cốt lõi giữa hệ thống giáo dục đại học và bộ khung năng lực thị trường lao động với độ chính xác cao.

## 2. Technology Stack

| Component | Technology | Purpose |
|---|---|---|
| Core Pipeline | Python 3.10+ | Môi trường lập trình chính |
| LLM Framework | LangChain & Pydantic | Parse schema và quản lý workflow LLM |
| Sparse Retrieval | RankBM25 | Tìm kiếm theo từ khóa chính xác (Lexical search) |
| Dense Retrieval | FAISS | Cơ sở dữ liệu Vector tìm kiếm theo ngữ nghĩa |
| Reranking | SentenceTransformers | CrossEncoder để đánh giá độ tương đồng sâu giữa Concept và ESCO |
| GenAI | Google Gemini API | Trích xuất từ khóa (Layer 1) và Xác thực lập luận (Layer 5) |
| Graph Integration| Neo4j Cypher | Định dạng đầu ra đồ thị |

## 3. Architecture

```mermaid
flowchart TD
    A[Course JSON Data] --> B[Layer 00: Ingestion & Validation]
    B --> C[Layer 005: Evidence Builder]
    C --> D[Layer 01: LLM Extraction]
    D --> E[Layer 02: Hybrid Retrieval]
    
    subgraph Retrieval
        E1[(BM25 Sparse)]
        E2[(FAISS Dense)]
        E --> E1 & E2
        E1 & E2 --> E3[RRF Fusion]
    end
    E3 --> F
    
    F[Layer 04: CrossEncoder Reranking] --> G[Layer 05: Expert Verification (Human-in-the-loop)]
    G --> H[Layer 06-10: Post-Processing & Export]
    H --> I[JSON & Cypher Export]
```

## 4. Components

| Component | Responsibility | Depends On |
| --------- | -------------- | ---------- |
| `TeachesSkillPipeline` | Orchestrator điều phối toàn bộ workflow từ Layer 0 đến Layer 10. | Tất cả các Layer bên dưới |
| `LLMExtractor` | Nhận diện và rút trích các cụm từ khóa chuyên môn (mentions) từ evidence (CLO/Bài học). | Gemini LLM |
| `RetrievalLayer` | Tìm kiếm ứng viên kỹ năng ESCO tiềm năng bằng Hybrid Search và dung hợp bằng RRF. | BM25, FAISS |
| `RerankDecisionLayer`| Tính điểm CrossEncoder và phân loại ứng viên thành Accepted/Rejected dựa trên ngưỡng cấu hình. | SentenceTransformers |
| `ExpertVerification` (Layer 5) | Đóng vai trò chuyên gia thẩm định (Human-in-the-loop) để phê duyệt hoặc loại bỏ các kỹ năng bị gán ghép sai ngữ cảnh, đảm bảo chất lượng cuối cùng. | Chuyên gia / LLM Queue |
| `PostProcessingLayer`| Gộp nhóm các evidence bị trùng lặp, tính final_score và sinh file kết quả đầu ra. | - |

## 5. Data Flow

```text
Course JSON Input
  ↓
Validation & Chunking (Biến các CLO/Bài học thành Evidence Units)
  ↓
LLM Extraction (Lấy ra các Concept Tags/Mentions)
  ↓
Hybrid Retrieval (BM25 + FAISS trả về Top-K ESCO Skills ứng viên)
  ↓
Reranking (Chấm điểm từng cặp Concept-ESCO bằng AI CrossEncoder)
  ↓
Expert Verification (Chuyên gia thẩm định lại chuỗi logic và kết quả)
  ↓
Post-Processing (Phân loại Kỹ năng/Kiến thức, lưu JSON & Cypher)
```

## 6. Interfaces

| Interface | Direction | Input | Output | Purpose |
| --------- | --------- | ----- | ------ | ------- |
| `run_course()` | Internal | `course_code: str`, `contract_dir: Path` | `list[SkillTeacherRecord]` | Thực thi toàn bộ pipeline cho 1 môn học duy nhất |
| `run_all()` | Internal | `contract_dir: Path` | `dict[str, list[SkillTeacherRecord]]` | Chạy pipeline hàng loạt (batch) cho tất cả môn học trong thư mục |

## 7. Dependencies

### Internal Dependencies
* `extract-translate-data` (Luồng M2/M3) → Cung cấp schema dữ liệu JSON đầu vào chuẩn hóa (Course, CLOs, Mục tiêu...).

### External Dependencies
* `google-generativeai` → Cung cấp API LLM Gemini dùng cho Extraction và Verification.
* `faiss-cpu` / `rank_bm25` → Cung cấp công cụ tìm kiếm và lọc dữ liệu tốc độ cao cho bộ từ điển ESCO.
* `sentence-transformers` → Cung cấp Pretrained Model cho bước Reranking.

## 8. Configuration

| Configuration | Purpose |
| ------------- | ------- |
| `PipelineConfig` | Class trung tâm lưu trữ toàn bộ tham số kỹ thuật. |
| `FAISS_INDEX_PATH` | Đường dẫn nạp dữ liệu vector cho Dense Retrieval. |
| `RRF_K` | Hằng số tối ưu hóa dung hợp thuật toán Reciprocal Rank Fusion. |
| `RERANK_THRESHOLD_*` | Ngưỡng điểm quyết định việc một Skill được Accepted hay Rejected. |

## 9. Error Handling & Validation

* **Input validation**: Layer 00 (`validate_course`) đảm bảo cấu trúc JSON của môn học đủ dữ liệu (không rỗng, có CLO/bài học) trước khi chạy để tránh crash các hàm NLP.
* **Exception handling**: Bắt lỗi (`try/except`) độc lập ở từng môn học trong hàm `run_all()`, giúp cả tiến trình không bị gián đoạn nếu 1 môn bị lỗi dữ liệu.
* **Logging**: Sử dụng `logging` tiêu chuẩn để in ra chi tiết số lượng candidate qua từng phễu (Layer) và ghi chép lỗi.

## 10. Testing

* **Test framework**: Pytest / Native Python scripts.
* **Unit/Integration tests**: Script `run_test.py` được thiết kế để chạy end-to-end integration test cho một môn học cụ thể nhằm kiểm chứng toàn bộ data flow của pipeline.

## 11. Architecture Summary

Luồng xử lý dữ liệu này là trái tim của hệ thống KG, tự động map chuyên môn môn học với ESCO Skill thông qua mô hình phễu 5 lớp (Layered Architecture). Công nghệ nổi bật là sự kết hợp giữa kỹ thuật Hybrid Retrieval truyền thống (FAISS/BM25) để tìm ứng viên và sức mạnh Deep Learning (CrossEncoder) để tinh chỉnh độ chính xác, cùng bước chốt hạ là Chuyên gia thẩm định (Human-in-the-loop) đảm bảo chất lượng tuyệt đối. Thiết kế luồng xử lý một chiều rõ ràng, tự động phân tách và xử lý ngoại lệ giúp hệ thống hoạt động vô cùng ổn định trên dữ liệu lớn.
