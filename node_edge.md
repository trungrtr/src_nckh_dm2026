# Thống kê Thực thể và Quan hệ trong Knowledge Graph

Dưới đây là bảng thống kê chi tiết số lượng các Nodes (Thực thể) và Relationships (Quan hệ) hiện có trong đồ thị tri thức (Knowledge Graph). **Toàn bộ cấu trúc thực thể và các mối quan hệ (edges) kết nối chúng đều được tự động trích xuất bằng Mô hình ngôn ngữ lớn (LLM)** từ các văn bản đề cương thô.

## 1. Các Thực thể (Nodes)

| Nhãn Thực Thể (Node Label) | Tên tiếng Việt tương đương | Số lượng | Phương pháp khởi tạo |
| :--- | :--- | :--- | :--- |
| **Program** | Chương trình đào tạo | 2 | Trích xuất bằng LLM |
| **CourseGroup** | Nhóm học phần | 79 | Trích xuất bằng LLM |
| **Course** | Học phần (Môn học) | 129 | Trích xuất bằng LLM |
| **CourseObjective** | Mục tiêu học phần | 132 | Trích xuất bằng LLM |
| **CLO** | Chuẩn đầu ra (Course Learning Outcome) | 190 | Trích xuất bằng LLM |
| **Lesson** | Bài học / Chương | 860 | Trích xuất bằng LLM |
| **ConceptTag** | Khái niệm trích xuất (Entity thô) | 1.753 | Trích xuất bằng LLM |
| **Occupation** | Nghề nghiệp (chuẩn ESCO) | 30 | Nạp từ điển ESCO |
| **Skill** | Kỹ năng / Kiến thức (chuẩn ESCO) | 692 | Nạp từ điển ESCO |
| **Tổng số Nodes** | | **3.867** | |

---

## 2. Các Quan hệ (Relationships)

| Tên Quan Hệ (Relationship) | Ý nghĩa (Từ -> Đến) | Số lượng | Phương pháp trích xuất |
| :--- | :--- | :--- | :--- |
| **EVIDENCE_FOR** | Bằng chứng văn bản -> Kỹ năng/Concept | 14.679 | Trích xuất bằng LLM |
| **HAS_CONCEPT** | Môn học/Bài học -> Khái niệm trích xuất | 2.383 | Trích xuất bằng LLM |
| **REQUIRES_OPTIONAL_SKILL**| Nghề nghiệp -> Kỹ năng tùy chọn | 1.590 | Nạp từ điển ESCO |
| **HAS_LESSON** | Môn học -> Bài học | 860 | Trích xuất bằng LLM |
| **REQUIRES_ESSENTIAL_SKILL**| Nghề nghiệp -> Kỹ năng thiết yếu | 846 | Nạp từ điển ESCO |
| **SUPPORTS_KNOWLEDGE** | Môn học -> Hỗ trợ Kiến thức | 379 | Trích xuất bằng LLM |
| **TEACHES_SKILL** | Môn học -> Dạy Kỹ năng trực tiếp | 373 | Trích xuất bằng LLM |
| **TEACHES_KNOWLEDGE** | Môn học -> Dạy Kiến thức trực tiếp | 269 | Trích xuất bằng LLM |
| **BELONGS_TO** | Môn học -> Nhóm học phần | 233 | Trích xuất bằng LLM |
| **HAS_COURSE** | Chương trình ĐT -> Môn học | 233 | Trích xuất bằng LLM |
| **HAS_CLO** | Môn học -> Chuẩn đầu ra | 190 | Trích xuất bằng LLM |
| **HAS_OBJECTIVE** | Môn học -> Mục tiêu học phần | 132 | Trích xuất bằng LLM |
| **PREREQUISITE** | Môn học -> Tiên quyết -> Môn học | 41 | Trích xuất bằng LLM |
| **SUPPORTS_SKILL** | Môn học -> Hỗ trợ Kỹ năng | 25 | Trích xuất bằng LLM |
| **LEARN_BEFORE** | Môn học -> Học trước -> Môn học | 21 | Trích xuất bằng LLM |
| **Tổng số Edges** | | **22.254** | |

---

> **Nhận xét nhanh:**
> - Hệ thống hiện tại có quy mô **~3.800 nodes** và hơn **22.000 edges**.
> - Lượng cạnh `EVIDENCE_FOR` chiếm đa số (hơn 14k), cho thấy LLM đã trích xuất rất kỹ các dấu vết (provenance) từ văn bản gốc đến các kỹ năng nhằm phục vụ tính minh bạch (Explainability).
> - Thông qua quá trình đọc hiểu và phân tích văn bản, LLM không chỉ dựng thành công cấu trúc chi tiết của các môn học (bài học, mục tiêu, CLO) mà còn **trích xuất và kết nối trực tiếp** nội dung giảng dạy vào **692 kỹ năng/kiến thức chuẩn ESCO** với hơn **1.000 kết nối** (`TEACHES_*` và `SUPPORTS_*`).