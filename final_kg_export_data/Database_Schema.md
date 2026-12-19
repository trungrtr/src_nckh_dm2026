# Từ Điển Dữ Liệu (Data Dictionary) - Đồ thị Tri Thức (Knowledge Graph)

Tài liệu này định nghĩa cấu trúc của tất cả các bảng (Nodes) và các quan hệ (Relationships) được trích xuất từ dữ liệu của Đề cương chi tiết (Syllabus) và ESCO.

---

## 1. Các bảng Thực thể (Nodes)

### 1.1 Chương trình đào tạo (`ChuongTrinhDaoTao.csv`)
Lưu trữ thông tin về một chương trình đào tạo cụ thể.
- `ma_ctdt`: Mã chương trình đào tạo (Ví dụ: IT-2023).
- `ten_ctdt`: Tên chương trình đào tạo (Ví dụ: Công nghệ thông tin).
- `bac_dao_tao`: Bậc đào tạo (Đại học, Cao học...).
- `phien_ban`: Phiên bản/năm ban hành chương trình.

### 1.2 Nhóm học phần (`NhomHocPhan.csv`)
Nhóm các môn học theo khối kiến thức (cơ bản, cơ sở ngành, chuyên ngành...).
- `group_id`: Mã định danh nhóm học phần.
- `ten_nhom_vi`: Tên nhóm học phần (Tiếng Việt).
- `ten_nhom_en`: Tên nhóm học phần (Tiếng Anh).
- `loai_nhom`: Phân loại nhóm (Bắt buộc, Tự chọn).
- `tin_chi_yeu_cau`: Tổng số tín chỉ yêu cầu tích luỹ để hoàn thành nhóm.
- `parent_group_id`: Mã nhóm cha (nếu có), thể hiện cấu trúc phân tầng của chương trình đào tạo.
- `ma_ctdt`: Mã chương trình đào tạo mà nhóm học phần này thuộc về.

### 1.3 Học phần (`HocPhan.csv`)
Lưu trữ thông tin của các môn học.
- `ma_hoc_phan`: Mã môn học (Ví dụ: IT3011).
- `ten_vi`: Tên môn học (Tiếng Việt).
- `ten_en`: Tên môn học (Tiếng Anh).
- `so_tin_chi_tong`: Tổng số tín chỉ.
- `mo_ta_tom_tat_vi`: Mô tả tóm tắt nội dung môn học (Tiếng Việt).
- `mo_ta_tom_tat_en`: Mô tả tóm tắt nội dung môn học (Tiếng Anh).
- `hoc_ky_goi_y`: Học kỳ dự kiến học.
- `loai_hoc_phan`: Loại học phần (Bắt buộc, Tự chọn...).

### 1.4 Mục tiêu học phần (`MucTieuHocPhan.csv`)
Các mục tiêu chung mà môn học hướng tới.
- `mucTieu_id`: ID mục tiêu.
- `loai_muc_tieu`: Loại mục tiêu.
- `ma_muc_tieu`: Mã mục tiêu (Ví dụ: M1, M2).
- `noi_dung_vi`: Nội dung mục tiêu (Tiếng Việt).
- `noi_dung_en`: Nội dung mục tiêu (Tiếng Anh).

### 1.5 Chuẩn đầu ra học phần - CLO (`CLO.csv`)
Chuẩn đầu ra chi tiết của môn học (Course Learning Outcomes).
- `clo_id`: Mã định danh CLO.
- `ma_cdr_goc`: Mã chuẩn đầu ra (Ví dụ: CLO1.1).
- `noi_dung_vi`: Nội dung CLO (Tiếng Việt).
- `noi_dung_en`: Nội dung CLO (Tiếng Anh).
- `pi_so`: Mảng các Performance Indicators (PI) liên kết.
- `muc_do`: Mảng đánh giá mức độ đạt được (Bloom's Taxonomy).

### 1.6 Bài học (`Bai.csv`)
Chi tiết các chương/bài học trong đề cương.
- `lesson_id`: ID bài học.
- `so_thu_tu`: Số thứ tự bài học.
- `ten_bai_vi`: Tên bài học (Tiếng Việt).
- `ten_bai_en`: Tên bài học (Tiếng Anh).
- `noi_dung_tom_tat_vi`: Tóm tắt nội dung bài học (Tiếng Việt).
- `noi_dung_tom_tat_en`: Tóm tắt nội dung bài học (Tiếng Anh).

### 1.7 Kỹ năng ESCO (`KyNangESCO.csv`)
Danh mục các kỹ năng, kiến thức và năng lực chuẩn Châu Âu (ESCO).
- `skill_uri`: Định danh URI duy nhất của kỹ năng từ ESCO.
- `concept_type`: Loại khái niệm (KnowledgeSkillCompetence).
- `skill_type`: Phân loại (knowledge hoặc skill/competence).
- `reuse_level`: Cấp độ sử dụng (cross-sector, sector-specific...).
- `preferred_label`: Tên kỹ năng chính thức.
- `alternative_labels`: Mảng các tên gọi thay thế/từ đồng nghĩa.
- `hidden_labels`: Mảng các nhãn ẩn (dùng cho tìm kiếm).
- `status`: Trạng thái của dữ liệu (released...).
- `modified_date`: Ngày chỉnh sửa gần nhất.
- `in_scheme`: Mảng URL các lược đồ khái niệm chứa kỹ năng này.
- `description`: Đoạn mô tả chi tiết giải thích kỹ năng/kiến thức này là gì.
- `uniskill_domain`: Nhóm kỹ năng tổng hợp.
- `domain_reason`: Lý do nhóm kỹ năng.

### 1.8 Nghề nghiệp ESCO (`NgheNghiepESCO.csv`)
Danh mục các ngành nghề CNTT theo chuẩn ESCO.
- `occupation_uri`: Định danh URI duy nhất của nghề nghiệp.
- `concept_type`: Loại khái niệm (Occupation).
- `isco_group`: Mã nhóm ISCO.
- `preferred_label`: Tên nghề nghiệp chính thức (Tiếng Anh).
- `job_title_vi`: Tên nghề nghiệp được dịch sang Tiếng Việt.
- `alternative_labels`: Mảng các tên nghề gọi thay thế.
- `hidden_labels`: Nhãn ẩn.
- `status`: Trạng thái của dữ liệu.
- `modified_date`: Ngày chỉnh sửa gần nhất.
- `regulated_profession_note`: Ghi chú về quy định hành nghề.
- `in_scheme`: Mảng lược đồ chứa nghề nghiệp này.
- `description`: Đoạn mô tả chi tiết giải thích công việc của nghề nghiệp.
- `code`: Mã nghề nghiệp chi tiết.
- `nace_code`: Mã NACE.

### 1.9 Khái niệm / Tag (`ConceptTag.csv`)
Các khái niệm/từ khóa (Tags) được trích xuất tự động từ văn bản.
- `normalized`: Chuỗi định danh đã chuẩn hóa chữ thường.
- `text`: Cụm từ vựng gốc xuất hiện trong văn bản.
- `loai`: Phân loại từ khóa.

---

## 2. Các bảng Quan hệ (Relationships)

Mọi bảng quan hệ đều có ít nhất 3 trường chung là `source_id`, `target_id`, và `type`. 

### 2.1 Cấu trúc chương trình & Đề cương
- **`rel_HAS_COURSE.csv`** (Nhóm học phần -> Học phần)
  - `source_id`: `group_id`
  - `target_id`: `ma_hoc_phan`
- **`rel_BELONGS_TO.csv`** (Học phần -> Chương trình đào tạo)
  - `source_id`: `ma_hoc_phan`
  - `target_id`: `ma_ctdt`
- **`rel_HAS_CLO.csv`** (Học phần -> CLO)
  - `source_id`: `ma_hoc_phan`
  - `target_id`: `clo_id`
- **`rel_HAS_OBJECTIVE.csv`** (Học phần -> Mục tiêu)
  - `source_id`: `ma_hoc_phan`
  - `target_id`: `mucTieu_id`
- **`rel_HAS_LESSON.csv`** (Học phần -> Bài học)
  - `source_id`: `ma_hoc_phan`
  - `target_id`: `lesson_id`

### 2.2 Ánh xạ Dữ liệu ESCO
- **`rel_REQUIRES_ESSENTIAL.csv`** (Nghề nghiệp ESCO -> Kỹ năng ESCO thiết yếu)
  - `source_id`: `occupation_uri`
  - `target_id`: `skill_uri`
  - `skillType`: Phân loại (skill/competence / knowledge).
- **`rel_REQUIRES_OPTIONAL.csv`** (Nghề nghiệp ESCO -> Kỹ năng ESCO tùy chọn)
  - `source_id`: `occupation_uri`
  - `target_id`: `skill_uri`
  - `skillType`: Phân loại (skill/competence / knowledge).
- *Ghi chú:* File gốc `rel_REQUIRES_SKILL.csv` (chứa trường `relationType`: essential / optional) được duy trì để tương thích ngược.

### 2.3 Liên kết Syllabus và ESCO (Mapping)
Các quan hệ này thể hiện sự tương đồng/đóng góp của môn học (CLO, Lesson) đối với chuẩn Kỹ năng/Kiến thức của ESCO, được phát hiện bằng AI.
Thuộc tính đính kèm:
- `retrieval_score`: Điểm độ tương đồng ngữ nghĩa.
- `validation_confidence`: Độ tự tin xác thực (High, Medium, Low).

- **`rel_TEACHES_SKILL.csv`** (Học phần -> Kỹ năng)
- **`rel_TEACHES_KNOWLEDGE.csv`** (Học phần -> Kiến thức)
- **`rel_SUPPORTS_SKILL.csv`** (Học phần -> Kỹ năng - Mức độ hỗ trợ nhẹ hơn)
- **`rel_SUPPORTS_KNOWLEDGE.csv`** (Học phần -> Kiến thức - Mức độ hỗ trợ nhẹ hơn)

### 2.4 Trích xuất từ khóa
- **`rel_HAS_CONCEPT.csv`** (Nhiều loại Node -> ConceptTag)
  - Liên kết các thực thể như Môn học, Bài học, ESCO với từ khóa.
- **`rel_EVIDENCE_FOR.csv`** (Nhiều loại Node -> Node)
  - Mối liên kết hỗ trợ dùng trong suy luận KG nội bộ.
