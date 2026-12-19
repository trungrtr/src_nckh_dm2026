# Kiến Trúc Phân Hệ `pipeline-data` (Data Hub)

Phân hệ `pipeline-data` đóng vai trò là xương sống của toàn bộ dự án, chịu trách nhiệm thu thập dữ liệu phi cấu trúc, làm sạch, trích xuất thông tin, và xây dựng Đồ thị Tri thức (Knowledge Graph - KG) chuẩn hóa dựa trên bộ từ điển kỹ năng nghề nghiệp Châu Âu (ESCO).

Kiến trúc được thiết kế theo dạng phân tầng (Layered Architecture) với tư tưởng **Data Hub**, làm nơi giao tiếp chung giữa các sub-modules.

---

## 1. Cấu trúc Thư Mục Cốt Lõi (Data Flow)

Dòng chảy dữ liệu đi qua 5 thư mục chính theo một vòng đời khép kín:

1. **`raw/` (Dữ liệu gốc):** Nơi chứa dữ liệu thô ban đầu.
   - `1_markdown/`: Các đề cương chi tiết môn học (PDF) đã được bóc tách bằng MinerU (OCR) thành định dạng Markdown.
   - `4_ctdt/`: Cấu trúc Chương trình đào tạo (CTĐT).
   - `5_mhtml/`: Các trang môn học đại cương được crawl trực tiếp từ website trường dưới dạng MHTML.
2. **`contract/` (Dữ liệu giao tiếp):** Nơi chứa kết quả JSON chuẩn hóa sau khi trích xuất. Đây là "hợp đồng dữ liệu" để chuyển giao giữa các module nội bộ.
3. **`esco_data/` (Từ điển tĩnh):** Chứa dữ liệu gốc của chuẩn ESCO (skills_en.csv, occupations_en.csv...).
4. **`review_queue/` (Hàng đợi kiểm duyệt):** Nơi chứa các kết quả suy luận không chắc chắn từ AI, chờ con người (chuyên gia) đánh giá (Human-in-the-loop).
5. **`final_kg_export/` (Dữ liệu đầu ra):** Đích đến cuối cùng chứa các file `.csv` gồm Node và Edge, đã sẵn sàng để nạp (MERGE) trực tiếp vào cơ sở dữ liệu đồ thị Neo4j.

---

## 2. Kiến Trúc Xử Lý (Processing Pipeline)

Toàn bộ quá trình xử lý được chia thành 4 bước (Tầng) rõ ràng:

### Bước 1: Thu thập & Tiền xử lý (Ingestion)
- Xử lý song song 3 luồng dữ liệu (Syllabus PDF, CTĐT, Web MHTML).
- **Đặc biệt:** Đối với các môn đại cương lấy từ Web thường bị khuyết thiếu phần Mục tiêu và Chuẩn đầu ra (CLO). Hệ thống sử dụng mô hình LLM để tự động sinh (completion) các phần bị khuyết này, sau đó yêu cầu chuyên gia kiểm duyệt lại (Human Review 100%).
- Đầu ra được chuẩn hóa qua **Pydantic Schema**.

### Bước 2: Trích xuất & Dịch thuật (Extraction - module `extract-translate-data`)
- **Extraction:** Văn bản (Mô tả, Mục tiêu, CLO, Bài học) được đưa qua framework **LangExtract** kết hợp cùng **Google Gemini (2.5 Flash/Pro)** để bóc tách các khái niệm (Mentions) đại diện cho kỹ năng / kiến thức.
- **Translation:** Nhằm tương thích với chuẩn ESCO (tiếng Anh), toàn bộ các Mentions tiếng Việt được hệ thống tự động dịch sang tiếng Anh. Dữ liệu đầu ra được lưu tại thư mục `contract/`.

### Bước 3: Ánh xạ chuẩn ESCO (Mapping - module `esco-skill-mapping`)
Đây là khâu quan trọng nhất, dùng để liên kết các Mentions đã bóc tách với các kỹ năng chuẩn của ESCO, được thiết kế tối ưu để chạy không cần GPU:
1. **Candidate Generation (Sinh ứng viên):** Chạy song song 4 phương pháp Ensemble NLP để tối đa độ phủ (ESCOXLM-R, esco-extract-skill, SkillSpan, và cuối cùng dùng LLM Gemini làm Fallback nếu các cách trên thất bại).
2. **Retrieval & Fusion (Truy xuất):** Đối sánh text với `esco_data/` qua tìm kiếm lai: **BM25** (từ vựng) + **FAISS** (ngữ nghĩa dense vector). Kết quả hợp nhất bằng **RRF** (Reciprocal Rank Fusion).
3. **Rerank & Triage (Chấm điểm & Phân luồng):** Top ứng viên được chấm điểm lại bằng **Cross-Encoder UniSkill**. Dựa vào ngưỡng điểm, hệ thống chia làm 3 luồng:
   - **Auto-Accept:** Chấp nhận ngay.
   - **Auto-Reject:** Loại bỏ ngay.
   - **Borderline (Nửa vời):** Đẩy vào thư mục `review_queue/` để chuyên gia đánh giá thủ công.

### Bước 4: Xây dựng Lược đồ Đồ thị (Graph Construction)
Dữ liệu cuối cùng được tổ chức thành một Đồ thị Tri thức phức hợp:
- **6 Loại Thực Thể (Nodes):** Chương trình Đào tạo (CTDT), Nhóm/Học phần (Course), Mục tiêu (Objective), Chuẩn đầu ra (CLO), Bài học (Lesson), Khái niệm ESCO (Skill/Knowledge).
- **18 Loại Quan Hệ (Edges):** Chia làm 3 nhóm:
  - *Cấu trúc:* `HAS_COURSE`, `HAS_CLO`, `HAS_LESSON`...
  - *Ánh xạ KG:* `TEACHES_SKILL`, `SUPPORTS_KNOWLEDGE`...
  - *Bổ trợ/Ràng buộc:* `REQUIRES_ESSENTIAL`, `REQUIRES_OPTIONAL`, `EVIDENCE_FOR`, `TIEN_QUYET`, `HOC_TRUOC`...

Dữ liệu cuối cùng được dump ra thư mục `final_kg_export/` dưới dạng hàng loạt file CSV, hoàn tất vòng đời chuẩn bị dữ liệu.

---

## 3. Tóm Lược Ưu Điểm
- **Tự động & Mô đun hóa:** Tách biệt rõ ràng khâu Trích xuất (LLM) và khâu Ánh xạ (NLP/ML), giao tiếp qua Contract JSON.
- **Chống sai lệch (Anti-Hallucination):** Ứng dụng quy trình Human-in-the-loop (chờ review) và LLM Fallback giúp giảm thiểu lỗi ảo giác.
- **Minh bạch (Explainable):** Mọi mối quan hệ ánh xạ với ESCO (`TEACHES_SKILL`) đều được truy vết nguồn gốc qua cạnh `EVIDENCE_FOR` nối tới chính xác text trong Đề cương.
