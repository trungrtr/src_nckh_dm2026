# 4.2 Xây dựng Đồ thị Tri thức

Quá trình xây dựng Đồ thị Tri thức (Knowledge Graph - KG) trong nghiên cứu này được chia thành 4 phần chính nhằm chuyển đổi dữ liệu thô, phi cấu trúc thành mạng lưới tri thức có tính liên kết cao và tuân thủ chặt chẽ theo chuẩn ESCO. Toàn bộ kiến trúc được thiết kế theo dạng phân tầng (Layered Architecture), đảm bảo tính module hóa và dễ dàng mở rộng.

## 4.2.1 Thu thập & tiền xử lý dữ liệu

Do đặc thù dữ liệu đầu vào đa dạng về định dạng và mức độ chi tiết, quá trình thu thập và tiền xử lý được chia thành 3 luồng (Flows) xử lý song song để tạo ra các Data Contract (Dữ liệu giao tiếp chuẩn hóa):

*   **Luồng Syllabus (PDF):** Đề cương chi tiết học phần dạng ảnh scan được xử lý qua công cụ **MinerU** (OCR) để bóc tách văn bản thô.
*   **Luồng CTDT (PDF/HTML):** Trích xuất thông tin chương trình đào tạo tổng thể trực tiếp.
*   **Luồng Môn đại cương (MHTML - crawler HAUI):** Các trang chi tiết học phần được tải trực tiếp từ web nhà trường (HAUI) dưới dạng MHTML, sau đó bóc tách bằng parser Python truyền thống (không dùng LLM). Do thiếu vắng Mục tiêu và CLO trong dữ liệu gốc, mô hình LLM được sử dụng để sinh tự động (completion) và yêu cầu con người kiểm duyệt (Human Review 100%).

Tất cả dữ liệu sau bóc tách đều được kiểm tra tính hợp lệ (Data Validation) thông qua **Pydantic Schema**, đảm bảo dữ liệu đầu ra tuân thủ cấu trúc JSON đồng nhất trước khi chuyển sang các tầng xử lý tiếp theo.

## 4.2.2 Trích xuất thông tin học phần

Quá trình trích xuất thông tin có cấu trúc và dịch thuật được thực hiện qua các bước:

*   **Extraction (Layer 1):** Dữ liệu văn bản từ Bước tiền xử lý (bao gồm Mô tả, Mục tiêu, CLO, Bài học) được đưa qua framework **LangExtract** kết hợp với **Google Gemini (2.5 Flash/Pro)** để trích xuất các cụm từ quan trọng (Mentions) đại diện cho kỹ năng hoặc kiến thức. Đối với luồng dữ liệu bị khuyết thiếu (như môn đại cương), Gemini đảm nhiệm thêm vai trò điền khuyết (completion).
*   **Translation (Layer 2):** Vì chuẩn ESCO sử dụng tiếng Anh là ngôn ngữ trung tâm, toàn bộ các thực thể, nội dung mục tiêu, CLO và bài học được trích xuất bằng tiếng Việt đều được dịch tự động sang tiếng Anh. Đầu ra của bước này tạo ra phiên bản dữ liệu song ngữ, gồm 4 file JSON độc lập cho mỗi học phần (`hoc_phan`, `clo`, `bai_hoc`, `muc_tieu`).

## 4.2.3 Liên kết kỹ năng ESCO

Đóng vai trò cốt lõi trong hệ thống, giai đoạn này ánh xạ các Mentions đã trích xuất sang các khái niệm (concept) kỹ năng/kiến thức chuẩn của ESCO, được thiết kế tối ưu để có thể chạy mà không phụ thuộc vào GPU:

*   **Sinh ứng viên (Candidate Generation):** Áp dụng kỹ thuật Ensemble NLP từ 4 nguồn chạy song song để tối đa hóa độ phủ (Recall):
    1.  **ESCOXLM-R**: Sử dụng 2 checkpoint token-classification (skill head và knowledge head) trích xuất trực tiếp mention.
    2.  **esco-extract-skill**: Công cụ nội bộ tìm trực tiếp ứng viên ESCO.
    3.  **SkillSpan**: Cung cấp mention bổ sung từ domain job-posting.
    4.  **Gemini LLM Fallback**: Chỉ kích hoạt khi 3 nguồn trên thất bại, giúp tối ưu chi phí API.
*   **Truy xuất và Hợp nhất (Retrieval & Fusion):** Các mention thô được đối sánh với cơ sở dữ liệu ESCO thông qua hệ thống tìm kiếm kết hợp **BM25** (cho từ vựng chính xác) và **Dense Retrieval bằng FAISS** (tìm kiếm theo ngữ nghĩa). Kết quả từ các luồng được hợp nhất bằng thuật toán **RRF (Reciprocal Rank Fusion)**.
*   **Xếp hạng lại & Quyết định (Rerank & Triage):** Top các ứng viên ESCO (Candidates) được đưa qua mô hình **Cross-Encoder UniSkill** (Pretrained, không fine-tune) để tính toán điểm tương đồng chi tiết. Dựa trên phân phối điểm số và cấu hình ngưỡng, hệ thống tự động phân loại ứng viên thành Accepted, Rejected, hoặc đẩy vào hàng đợi để con người đánh giá (Human Validation). Cuối cùng, tín hiệu từ Tầng 1 và loại mục tiêu được đối chiếu với `skill_type` của ESCO để phân định rõ ràng giữa Kỹ năng (Skill) và Kiến thức (Knowledge).

## 4.2.4 Lược đồ Đồ thị Tri thức

Kiến trúc Knowledge Graph được thiết kế chi tiết để thể hiện trọn vẹn cấu trúc chương trình đào tạo và sự liên kết với từ điển chuẩn Châu Âu:

*   **Node Types (6 loại Thực thể chính):** Lược đồ quy định các node trọng tâm đại diện cho nghiệp vụ cốt lõi, bao gồm: **Chương trình Đào tạo** (CTDT), **Nhóm/Học phần** (Course/Group), **Mục tiêu học phần** (Objective), **Chuẩn đầu ra** (CLO), **Bài học** (Lesson), và **Khái niệm chuẩn ESCO** (Kỹ năng/Nghề nghiệp). *(Bên cạnh đó, hệ thống còn hỗ trợ các Node phụ trợ như Concept Tag).*
*   **Relation Types (18 loại Quan hệ):** Các quan hệ được định nghĩa chi tiết để kết nối mạng lưới, chia thành 3 nhóm chính:
    1.  *Cấu trúc CTDT & Đề cương*: `HAS_COURSE`, `BELONGS_TO`, `HAS_CLO`, `HAS_OBJECTIVE`, `HAS_LESSON`.
    2.  *Ánh xạ Học phần - ESCO (Mapping)*: `TEACHES_SKILL`, `TEACHES_KNOWLEDGE`, `SUPPORTS_SKILL`, `SUPPORTS_KNOWLEDGE` (luôn đi kèm thông tin về nguồn gốc sinh dữ liệu và điểm số truy xuất).
    3.  *Ràng buộc kỹ năng & Từ khóa bổ sung*: `REQUIRES_ESSENTIAL`, `REQUIRES_OPTIONAL`, `HAS_CONCEPT`, `EVIDENCE_FOR`...
*   **Giai đoạn xây dựng (4 Giai đoạn):**
    1.  *Tiếp nhận & Validation (Ingestion)*: Nạp và kiểm định 4 loại JSON contract.
    2.  *Gom nhóm Bằng chứng (Evidence Builder)*: Tiền xử lý, gom các text vào các đơn vị Bằng chứng (Mô tả, Mục tiêu, CLO, Bài học) và cấp trọng số theo độ giàu thông tin.
    3.  *Liên kết & Suy luận (Mapping)*: Chạy pipeline NLP/LLM để trích xuất và ánh xạ với ESCO (Tầng 1-7).
    4.  *Hậu kỳ & Xuất bản (Post-processing & Export)*: Chuẩn hóa nhãn, lưu vết nguồn gốc (provenance), và kết xuất thành định dạng chuẩn (CSV) sẵn sàng nạp vào Neo4j.
