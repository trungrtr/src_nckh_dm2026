# Bản Đồ Dữ Liệu - Đồ Thị Tri Thức (Knowledge Graph Data Map)

Tài liệu này xác định lại bản đồ dữ liệu (Data Map) cho đồ thị tri thức được sinh ra trong hệ thống (`final_kg_export`). Đồ thị này đóng vai trò kết nối giữa **Hệ thống giáo dục (Đề cương môn học)** và **Thị trường lao động (Chuẩn ESCO Châu Âu)**.

---

## 🏛️ 1. CÁC THỰC THỂ (NODES)
Đây là các đối tượng chính tồn tại độc lập trong đồ thị tri thức.

| Tên Thực thể (Tên File) | Ý nghĩa & Mô tả | Các Thuộc tính cốt lõi (Attributes) |
| :--- | :--- | :--- |
| **Program** | **Chương trình đào tạo:** Thông tin cấp cao nhất của hệ thống học thuật (VD: Công nghệ thông tin, Khoa học máy tính). | `ma_ctdt`, `ten_ctdt`, `bac_dao_tao`, `phien_ban` |
| **CourseGroup** | **Nhóm môn học:** Cách trường phân loại môn học (VD: Khối kiến thức cơ sở ngành, Khối chuyên ngành...). | `group_id`, `ten_nhom`, `loai_nhom`, `tin_chi_yeu_cau`, `parent_group_id` |
| **Course** | **Môn học (Course):** Đơn vị đào tạo cốt lõi. Chứa thông tin về số lượng tín chỉ, mô tả môn học và các học kỳ gợi ý. | `course_id`, `name_vi`, `name_en`, `total_credits`, `description_vi/en`, `recommended_semester`, `course_type` |
| **CourseObjective** | **Mục tiêu khóa học (Course Objectives):** Những tuyên bố chung về những gì môn học hướng tới (Ký hiệu M1, M2...). | `objective_id`, `objective_code`, `objective_type`, `content_vi/en` |
| **CLO** | **Chuẩn đầu ra (Course Learning Outcomes):** Đầu ra chi tiết của môn học (Ký hiệu CLO1.1, CLO2.2...), thường đi kèm mức độ phân loại Bloom (Bloom's Taxonomy). | `clo_id`, `original_clo_code`, `content_vi/en`, `pi_indicators`, `bloom_level` |
| **Lesson** | **Bài học/Chương (Lessons):** Thông tin nội dung chi tiết của từng buổi giảng dạy trên lớp. | `lesson_id`, `so_thu_tu`, `ten_bai_vi/en`, `noi_dung_tom_tat` |
| **Occupation** | **Nghề nghiệp chuẩn Châu Âu (Occupations):** Các chức danh công việc trong ngành CNTT theo chuẩn ESCO (VD: Data Engineer, Cloud Architect). | `occupation_uri`, `isco_group`, `preferred_label`, `job_title_vi`, `description` |
| **Skill** | **Kỹ năng & Kiến thức (Skills/Knowledge):** Tập hợp các năng lực yêu cầu của thị trường lao động theo chuẩn ESCO. | `skill_uri`, `concept_type`, `skill_type` (skill/knowledge), `preferred_label`, `description` |
| **ConceptTag** | **Khái niệm tự do (Tags):** Các từ khóa được Trí tuệ nhân tạo (NLP) bóc tách tự động từ văn bản giúp tìm kiếm dễ dàng hơn. | `normalized` (từ khóa chữ thường), `text`, `loai` |

---

## 🔗 2. CÁC QUAN HỆ (RELATIONSHIPS)
Các cạnh nối (Edges) giúp đồ thị có khả năng suy luận logic. Bất cứ quan hệ nào cũng có 3 trường cơ bản là `source_id`, `target_id` và `type`.

### Nhóm A: Quan hệ Cấu trúc Đào tạo (Học thuật)
- **`rel_HAS_COURSE`**: (Nhóm học phần $\rightarrow$ Học phần) - Môn học này thuộc nhóm kiến thức nào.
- **`rel_BELONGS_TO`**: (Học phần $\rightarrow$ Chương trình đào tạo) - Môn học thuộc ngành nào.
- **`rel_HAS_OBJECTIVE`**: (Học phần $\rightarrow$ Mục tiêu học phần).
- **`rel_HAS_CLO`**: (Học phần $\rightarrow$ Chuẩn đầu ra CLO).
- **`rel_HAS_LESSON`**: (Học phần $\rightarrow$ Bài học/Chương).
- **`rel_LEARN_BEFORE` / `rel_PREREQUISITE`**: (Học phần $\rightarrow$ Học phần) - Quy tắc ràng buộc môn học học trước và môn tiên quyết.

### Nhóm B: Quan hệ Thị trường (ESCO Ontology)
- **`rel_REQUIRES_ESSENTIAL`**: (Nghề nghiệp ESCO $\rightarrow$ Kỹ năng ESCO) - Nghề nghiệp đòi hỏi kỹ năng/kiến thức thiết yếu (`essential`).
- **`rel_REQUIRES_OPTIONAL`**: (Nghề nghiệp ESCO $\rightarrow$ Kỹ năng ESCO) - Nghề nghiệp đòi hỏi kỹ năng/kiến thức tùy chọn (`optional`).

### Nhóm C: Ánh xạ Đề cương & Thị trường lao động (Trái tim của hệ thống)
Đây là các quan hệ do AI (Mô hình COMPGCN/LLM) tự động ánh xạ giữa môn học và chuẩn kỹ năng ESCO, kèm theo các trường độ đo tin cậy (`retrieval_score`, `validation_confidence`).
- **`rel_TEACHES_SKILL`**: Môn học này **trực tiếp giảng dạy** một kỹ năng thực hành (Skill).
- **`rel_TEACHES_KNOWLEDGE`**: Môn học này **trực tiếp cung cấp** một lý thuyết/kiến thức nền (Knowledge).
- **`rel_SUPPORTS_SKILL`**: Môn học này **hỗ trợ gián tiếp** để sinh viên phát triển kỹ năng.
- **`rel_SUPPORTS_KNOWLEDGE`**: Môn học này **hỗ trợ gián tiếp** để sinh viên lĩnh hội lý thuyết.

### Nhóm D: Quan hệ Khai phá và Suy luận
- **`rel_HAS_CONCEPT`**: (Thực thể bất kỳ $\rightarrow$ ConceptTag) - Cho biết một Học phần, Bài học hay Kỹ năng đang đề cập tới Từ khóa/Khái niệm nào.
- **`rel_EVIDENCE_FOR`**: Các bằng chứng phục vụ cho việc truy xuất lại lý do tại sao AI lại quyết định liên kết một môn học với một Kỹ năng ESCO.
