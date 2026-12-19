# BÁO CÁO THỐNG KÊ THỰC THỂ (NODES) VÀ QUAN HỆ (RELATIONSHIPS)
## PHÂN HỆ: PIPELINE-DATA-V2 & KHO LƯU TRỮ ĐỒ THỊ TRI THỨC (NEO4J AURA)

- **Thời gian trích xuất & tổng hợp**: 2026-11-02
- **Nguồn dữ liệu Canonical**: `data/export/final_kg_export_canonical/`
- **Kho lưu trữ đồ thị tri thức**: Neo4j Aura Instance `c7690f8b` (`neo4j+s://c7690f8b.databases.neo4j.io`)
- **Cơ sở dữ liệu**: `c7690f8b`

---

### 1. BẢNG THỐNG KÊ CHI TIẾT CÁC LOẠI THỰC THỂ (NODES)

| STT | File dữ liệu CSV | Nhãn Tiếng Anh (Neo4j Primary) | Nhãn Tiếng Việt (Neo4j Alias) | Khóa định danh chính (`ID`) | Số lượng bản ghi | Tỷ lệ (%) | Mô tả ngữ nghĩa trong chương trình đào tạo |
| :---: | :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| 1 | `ConceptTag.csv` | `ConceptTag` | `ConceptTag` | `normalized` | **1,799** | 42.80% | Nhãn khái niệm/thuật ngữ kỹ thuật cốt lõi trích xuất từ đề cương |
| 2 | `Lesson.csv` | `Lesson` | `Bai` | `lesson_id` | **860** | 20.46% | Bài giảng/chủ đề chi tiết trong từng tuần/học phần |
| 3 | `Skill.csv` | `Skill` | `KyNangESCO` | `skill_uri` | **692** | 16.46% | Kỹ năng và kiến thức chuẩn hóa theo khung tham chiếu châu Âu ESCO |
| 4 | `CourseObjective.csv` | `CourseObjective` | `MucTieuHocPhan` | `mucTieu_id` | **360** | 8.57% | Mục tiêu tổng quát của học phần (Kiến thức, Kỹ năng, Mức độ tự chủ) |
| 5 | `CLO.csv` | `CLO` | `CLO` | `clo_id` | **252** | 6.00% | Chuẩn đầu ra chi tiết của học phần (Course Learning Outcomes) |
| 6 | `Course.csv` | `Course` | `HocPhan` | `ma_hoc_phan` | **129** | 3.07% | Học phần/môn học thuộc toàn bộ chương trình đào tạo ngành CNTT |
| 7 | `CourseGroup.csv` | `CourseGroup` | `NhomHocPhan` | `ma_nhom` | **79** | 1.88% | Khối/nhóm kiến thức phân loại (Đại cương, Cơ sở ngành, Chuyên ngành) |
| 8 | `Occupation.csv` | `Occupation` | `NgheNghiepESCO` | `occupation_uri`| **30** | 0.71% | Vị trí việc làm/nghề nghiệp mục tiêu theo phân loại ESCO ICT |
| 9 | `Program.csv` | `Program` | `ChuongTrinhDaoTao`| `ma_ctdt` | **2** | 0.05% | Chương trình đào tạo khung bậc đại học chuẩn |
| | **TỔNG CỘNG THỰC THỂ** | | | | **4,203** | **100.0%** | **4,203 Nodes duy nhất đã nạp lên Neo4j Aura** |

---

### 2. BẢNG THỐNG KÊ CHI TIẾT CÁC LOẠI QUAN HỆ (RELATIONSHIPS)

| STT | File dữ liệu CSV | Loại quan hệ trên Neo4j | Node nguồn (`Source`) | Node đích (`Target`) | Số lượng cạnh gốc (Canonical) | Số lượng cạnh trên Neo4j Aura (Gồm Alias & Dự đoán) | Ý nghĩa quan hệ trong đồ thị tri thức |
| :---: | :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| 1 | `rel_EVIDENCE_FOR.csv` | `EVIDENCE_FOR` | `ConceptTag` | `Skill` | 6,428 | 6,428 | Khái niệm kỹ thuật cung cấp bằng chứng cho kỹ năng ESCO |
| 2 | `rel_HAS_CONCEPT.csv` | `HAS_CONCEPT` | `Course` | `ConceptTag` | 2,053 | 2,053 | Học phần đề cập/giảng dạy khái niệm công nghệ |
| 3 | `rel_REQUIRES_OPTIONAL.csv` | `REQUIRES_OPTIONAL` | `Occupation` | `Skill` | 1,590 | 1,590 | Nghề nghiệp yêu cầu kỹ năng bổ trợ (Optional/Tùy chọn) |
| 4 | `rel_HAS_LESSON.csv` | `HAS_LESSON` | `Course` | `Lesson` | 860 | 860 | Học phần bao gồm các bài học/nội dung giảng dạy |
| 5 | `rel_REQUIRES_ESSENTIAL.csv` | `REQUIRES_ESSENTIAL`| `Occupation` | `Skill` | 846 | 846 | Nghề nghiệp bắt buộc phải có kỹ năng cốt lõi (Essential) |
| 6 | `rel_SUPPORTS_CLO.csv` | `SUPPORTS_CLO` | `Lesson` | `CLO` | 640 | 640 | Bài học phục vụ hoàn thành chuẩn đầu ra học phần |
| 7 | `rel_HAS_OBJECTIVE.csv` | `HAS_OBJECTIVE` | `Course` | `CourseObjective` | 360 | 360 | Học phần quy định các mục tiêu đào tạo tổng quát |
| 8 | `rel_HAS_CLO.csv` | `HAS_CLO` | `Course` | `CLO` | 252 | 252 | Học phần quy định chuẩn đầu ra sinh viên cần đạt |
| 9 | `rel_BELONGS_TO.csv` | `BELONGS_TO` | `Course` | `CourseGroup` | 233 | 233 | Học phần thuộc về khối kiến thức/nhóm môn học |
| 10 | `rel_HAS_COURSE.csv` | `HAS_COURSE` | `CourseGroup` | `Course` | 233 | 233 | Khối kiến thức quản lý danh mục các học phần |
| 11 | `rel_TEACHES_SKILL.csv` | `TEACHES_SKILL` | `Course` | `Skill` | 214 | 452 | Học phần trang bị kỹ năng ESCO (167 canonical + 285 dự đoán) |
| 12 | `rel_TEACHES_KNOWLEDGE.csv` | `TEACHES_KNOWLEDGE` | `Course` | `Skill` | 164 | 402 | Học phần trang bị kiến thức ESCO (118 canonical + 284 dự đoán) |
| 13 | `rel_SUPPORTS_KNOWLEDGE.csv`| `SUPPORTS_KNOWLEDGE` | `Course` | `Skill` | 157 | 421 | Học phần hỗ trợ củng cố kiến thức (138 canonical + 283 dự đoán) |
| 14 | `rel_PREREQUISITE.csv` | `PREREQUISITE` | `Course` | `Course` | 39 | 78 | Học phần tiên quyết (+ Alias tiếng Việt `TIEN_QUYET`) |
| 15 | `rel_SUPPORTS_SKILL.csv` | `SUPPORTS_SKILL` | `Course` | `Skill` | 28 | 310 | Học phần hỗ trợ rèn luyện kỹ năng (26 canonical + 284 dự đoán) |
| 16 | `rel_LEARN_BEFORE.csv` | `LEARN_BEFORE` | `Course` | `Course` | 21 | 42 | Học phần học trước (+ Alias tiếng Việt `HOC_TRUOC`) |
| | **TỔNG CỘNG QUAN HỆ** | | | | **14,118** | **15,200** | **Đầy đủ liên kết gốc, alias và 1,136 liên kết dự đoán CompGCN** |

---

### 3. TỔNG HỢP THEO PHÂN LỚP QUAN HỆ

1. **Cấu trúc chương trình & Giáo trình (Curriculum Hierarchy)**:
   - `BELONGS_TO` / `HAS_COURSE`: 466 quan hệ
   - `HAS_OBJECTIVE`, `HAS_CLO`, `HAS_LESSON`, `SUPPORTS_CLO`: 2,112 quan hệ
   - `PREREQUISITE`, `LEARN_BEFORE` (gồm alias): 120 quan hệ
   - **Tiểu kế**: 2,698 quan hệ.

2. **Ánh xạ Ngữ nghĩa Tri thức (Knowledge & Skill Mapping)**:
   - `HAS_CONCEPT`: 2,053 quan hệ
   - `EVIDENCE_FOR`: 6,428 quan hệ
   - `REQUIRES_ESSENTIAL`, `REQUIRES_OPTIONAL`: 2,436 quan hệ
   - **Tiểu kế**: 10,917 quan hệ.

3. **Liên kết Năng lực Đào tạo (Course - Skill Alignment)**:
   - Gốc (Canonical): 563 quan hệ
   - Suy luận mới bởi CompGCN (`predicted: true`): **1,136 quan hệ** (thuộc 58 học phần chuyên ngành IT)
   - **Tiểu kế**: 1,585 quan hệ.
