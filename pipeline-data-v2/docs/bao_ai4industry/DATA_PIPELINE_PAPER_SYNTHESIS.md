# Kiến trúc và Đường ống xử lý dữ liệu (Data Pipeline)
*(Tài liệu tổng hợp phục vụ viết báo khoa học/luận văn)*

Nghiên cứu xây dựng **tập dữ liệu/đồ thị tri thức** liên kết đề cương học phần của CTĐT Hệ thống thông tin tại IUH với danh mục nghề và kỹ năng ESCO được xác định trong phạm vi nghiên cứu. LLM, bộ truy xuất và mô hình xếp hạng là các thành phần hỗ trợ tạo, chuẩn hóa và rà soát ứng viên liên kết; đối tượng đóng góp là tập dữ liệu có bằng chứng truy vết, không phải một mô hình được tuyên bố khái quát cho mọi nghề hay chương trình đào tạo. Quy trình xử lý phân tầng gồm các bước sau:

## 1. Thu thập & Tiền xử lý dữ liệu (Data Ingestion & Preprocessing)
Do đặc thù đa dạng của dữ liệu đầu vào, quá trình thu thập được chia thành 3 luồng xử lý song song:
*   **Luồng Đề cương học phần (Syllabus PDF):** Sử dụng công cụ OCR chuyên dụng (MinerU) để bóc tách văn bản thô từ các ảnh scan hoặc file PDF không có cấu trúc.
*   **Luồng Chương trình đào tạo (CTĐT):** Trích xuất trực tiếp thông tin tổng thể và cấu trúc nhóm môn học từ các file PDF/HTML cấu trúc sẵn.
*   **Luồng Môn đại cương (MHTML):** Tải trực tiếp qua hệ thống Web Crawler nội bộ. Đối với dữ liệu bị khuyết thiếu (như Mục tiêu hay Chuẩn đầu ra - CLO), hệ thống ứng dụng Mô hình Ngôn ngữ Lớn (LLM) để tự động sinh văn bản (Completion) và thông qua kiểm duyệt (Human Review 100%).

Toàn bộ dữ liệu sau khi thu thập được kiểm tra tính hợp lệ chặt chẽ bằng **Pydantic Schema**, định dạng lại thành các "Data Contract" (dạng JSON) chuẩn hóa để làm ngôn ngữ giao tiếp chung cho các module nội bộ.

## 2. Trích xuất thông tin và Dịch thuật (Extraction & Translation)
Quá trình này chuyển đổi văn bản thuần túy thành các thực thể tri thức:
*   **Trích xuất (Layer 1):** Dữ liệu văn bản (gồm Mô tả, Mục tiêu, CLO, Bài học) được đưa qua framework **LangExtract** kết hợp với **Google Gemini (Zero-shot, Async Batching)** để trích xuất các "Cụm danh từ" (Mentions) cốt lõi đại diện cho kỹ năng hoặc kiến thức. Nhằm tối ưu chi phí (token), một *Course Filter* được thiết lập để lọc bỏ các môn đại cương không chứa kỹ năng chuyên ngành.
*   **Dịch thuật (Layer 2):** Do từ điển chuẩn ESCO lấy tiếng Anh làm trung tâm, mọi thực thể và văn bản tiếng Việt bóc tách được đều được hệ thống tự động dịch thuật sang tiếng Anh, tạo ra bộ dữ liệu song ngữ để lưu trữ và đối sánh.

## 3. Tìm kiếm lai và Đối sánh chuẩn ESCO (Hybrid Search & Mapping)
Được xem là lõi kỹ thuật của đường ống dữ liệu, thực hiện liên kết các Mentions với từ điển ESCO mà không bắt buộc phụ thuộc vào hệ thống tính toán (GPU) cường độ cao:
*   **Sinh ứng viên (Candidate Generation):** Kết hợp các nguồn NLP và truy xuất để đề xuất ứng viên liên kết; LLM được dùng như một thành phần hỗ trợ trong quy trình tạo tập dữ liệu, không phải đối tượng được huấn luyện để dự đoán trên mọi nhóm nghề.
*   **Truy xuất lai (Hybrid Retrieval):** Tìm kiếm kết hợp giữa đặc trưng từ vựng (**BM25 Sparse Retrieval**) và đặc trưng ngữ nghĩa (**FAISS Dense Vector**). Kết quả từ hai phương pháp sau đó được hợp nhất bằng thuật toán **RRF (Reciprocal Rank Fusion)**.
*   **Xếp hạng lại & Phân luồng (Rerank & Triage):** Top các ứng viên được mô hình **Cross-Encoder UniSkill** chấm điểm tương đồng chi tiết. Hệ thống phân định thành 3 luồng độc lập: Chấp nhận tự động (Auto-Accept), Loại bỏ (Auto-Reject), hoặc Đưa vào hàng đợi kiểm duyệt thủ công (Review Queue / Human-in-the-loop).
*   **Kiểm chứng bằng LLM (LLM Verification):** Các ứng viên qua ngưỡng được LLM đối chiếu với văn bản gốc như một bước hỗ trợ kiểm tra; đây không phải bảo đảm loại bỏ hoàn toàn dương tính giả. Chất lượng cuối cùng của tập dữ liệu cần được đánh giá bằng đối chiếu nhãn tham chiếu và/hoặc chuyên gia.

## 4. Xây dựng Đồ thị Tri thức (Knowledge Graph Construction)
Sau khi hoàn tất toàn bộ tiến trình ánh xạ, dữ liệu được kết xuất và tổ chức lại thành Đồ thị Mạng lưới Tri thức (Knowledge Graph):
*   **Các Thực thể (Nodes):** Gồm 6 loại thực thể chủ đạo bao phủ Hệ thống học thuật (*Chương trình đào tạo, Nhóm môn học, Học phần, Mục tiêu khóa học, CLO, Bài học*) và Chuẩn lao động ESCO (*Nghề nghiệp, Kỹ năng, Concept*).
*   **Các Mối quan hệ (Edges):** Thiết kế với 18 loại quan hệ ngữ nghĩa. Phân nhóm thành: Nhóm cấu trúc (vd: `HAS_COURSE`, `HAS_CLO`), Nhóm ánh xạ tri thức (vd: `TEACHES_SKILL`, `SUPPORTS_KNOWLEDGE`), và Nhóm bổ trợ (vd: `REQUIRES_ESSENTIAL`, `REQUIRES_OPTIONAL`).

## 5. Tóm lược ưu điểm của hệ thống
Hệ thống thể hiện 3 ưu điểm cốt lõi trong nghiên cứu:
1.  **Mô-đun hóa cao độ:** Tách biệt rõ ràng khâu Trích xuất bằng LLM (Layer 1) và khâu Ánh xạ bằng NLP/ML truyền thống (Layer 2-4), cho phép mở rộng độc lập.
2.  **Kháng Ảo giác (Anti-Hallucination):** Triển khai quy trình đánh giá chéo giữa Mô hình ML truyền thống, LLM Giám khảo, và quy trình tương tác với Chuyên gia con người (Human-in-the-loop).
3.  **Tính Minh bạch và Truy vết (Explainability & Provenance):** Mọi cạnh ánh xạ tri thức (như `TEACHES_SKILL`) đều được lưu trữ điểm số truy xuất (Retrieval/Rerank score) và có khả năng truy vết nguồn gốc (thông qua cạnh `EVIDENCE_FOR`) nối chính xác tới ngữ cảnh gốc trong Đề cương.

## 6. Cách diễn giải đánh giá
Các chỉ số Precision/Recall/F1 và kết quả rà soát chuyên gia phản ánh mức độ chính xác của các liên kết trong mẫu dữ liệu đã chọn, so với tập nhãn tham chiếu được mô tả. Chúng đánh giá quy trình hỗ trợ xây dựng tập dữ liệu trong phạm vi CTĐT và danh mục ESCO của nghiên cứu; không phải ước lượng khả năng tổng quát của mô hình sang mọi nghề, không chứng minh mọi cạnh ngoài mẫu đều chính xác, và không xác nhận trực tiếp năng lực sinh viên hay nhu cầu tuyển dụng.
