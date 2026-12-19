# BỔ SUNG VIẾT BÁO: 9 LỚP THỰC THỂ, 15 QUAN HỆ ONTOLOGY VÀ TÍNH NHẤT QUÁN SỐ LIỆU (`180 → 177 → 790`)

---

## 1. Bảng Mô tả 9 Lớp Thực thể (Entity Classes)

| Tầng | Lớp thực thể (`Label`) | Thuộc tính chính | Vai trò trong Đồ thị Tri thức |
| :--- | :--- | :--- | :--- |
| **Cấu trúc CTĐT** | `ChuongTrinhDaoTao` (`Program`) | `ma_ctdt`, `ten_ctdt`, `bac_dao_tao`, `phien_ban` | Đại diện chương trình đào tạo tổng thể (ngành HTTT `7480104`). |
| **Cấu trúc CTĐT** | `NhomHocPhan` (`CourseGroup`) | `group_id`, `ten_nhom_vi`, `loai_nhom`, `tin_chi_yeu_cau` | Nhóm/khối kiến thức bắt buộc hoặc tự chọn trong khung CTĐT. |
| **Cấu trúc CTĐT** | `HocPhan` (`Course`) | `ma_hoc_phan`, `ten_vi`, `ten_en`, `so_tin_chi_tong`, `loai_hoc_phan` | Học phần cụ thể, đơn vị trung tâm kết nối CTĐT với kỹ năng ESCO. |
| **Nội dung sư phạm** | `MucTieuHocPhan` (`CourseObjective`) | `mucTieu_id`, `ma_muc_tieu`, `loai_muc_tieu`, `noi_dung_vi` | Mục tiêu tổng quát mà học phần cam kết trang bị. |
| **Nội dung sư phạm** | `CLO` | `clo_id`, `ma_cdr_goc`, `noi_dung_vi`, `pi_so`, `muc_do` | Chuẩn đầu ra học phần, căn cứ chính để xác nhận quan hệ `TEACHES`. |
| **Nội dung sư phạm** | `Bai` (`Lesson`) | `lesson_id`, `so_thu_tu`, `ten_bai_vi`, `noi_dung_tom_tat_vi` | Nội dung bài học/chương mục chi tiết theo tuần trong đề cương. |
| **Cầu nối minh chứng** | `ConceptTag` | `normalized`, `text`, `loai` | Khái niệm/thuật ngữ chuyên môn bóc tách từ đề cương làm cầu nối ngữ nghĩa. |
| **Chuẩn ESCO** | `KyNangESCO` (`Skill`) | `skill_uri`, `preferred_label`, `skill_type`, `description` | Kỹ năng hoặc kiến thức chuẩn ESCO v1.2.1 (`skill/competence` \| `knowledge`). |
| **Chuẩn ESCO** | `NgheNghiepESCO` (`Occupation`) | `occupation_uri`, `preferred_label`, `isco_group`, `code` | Vị trí việc làm ICT mục tiêu theo phân loại ISCO-08/ESCO. |

---

## 2. Bảng Mô tả 15 Quan hệ Ontology (Ontology Relationships)

| Nhóm | Quan hệ (`Relation`) | Cặp thực thể `(Nguồn → Đích)` | Thuộc tính chính | Ý nghĩa ngữ nghĩa |
| :--- | :--- | :--- | :--- | :--- |
| **Cấu trúc CTĐT** | `HAS_COURSE` | `ChuongTrinhDaoTao → HocPhan` | — | CTĐT quản lý các học phần cấu thành. |
| **Cấu trúc CTĐT** | `BELONGS_TO` | `HocPhan → NhomHocPhan` | — | Học phần thuộc về khối/nhóm kiến thức. |
| **Cấu trúc CTĐT** | `HAS_LESSON` | `HocPhan → Bai` | — | Học phần gồm các bài học chi tiết. |
| **Cấu trúc CTĐT** | `HAS_CLO` | `HocPhan → CLO` | — | Học phần quy định các chuẩn đầu ra CLO. |
| **Cấu trúc CTĐT** | `HAS_OBJECTIVE` | `HocPhan → MucTieuHocPhan` | — | Học phần thiết lập các mục tiêu đào tạo. |
| **Ràng buộc học vụ** | `TIEN_QUYET` | `HocPhan → HocPhan` | `is_explicitly_empty`, `source` | Điều kiện tiên quyết bắt buộc thi đạt trước. |
| **Ràng buộc học vụ** | `HOC_TRUOC` | `HocPhan → HocPhan` | `is_explicitly_empty`, `source` | Điều kiện học trước về trình tự tiếp thu. |
| **Minh chứng vi mô** | `HAS_CONCEPT` | `HocPhan → ConceptTag` | `role` | Học phần đề cập/giảng dạy khái niệm chuyên môn. |
| **Minh chứng vi mô** | `EVIDENCE_FOR` | `ConceptTag → KyNangESCO` | `confidence`, `pipeline_source` | Khái niệm đóng vai trò minh chứng truy vết cho kỹ năng ESCO. |
| **Ánh xạ năng lực** | `TEACHES_SKILL` | `HocPhan → KyNangESCO` | `retrieval_score`, `validation_confidence`, `tier` | Học phần giảng dạy trực tiếp một kỹ năng (`skill/competence`). |
| **Ánh xạ năng lực** | `TEACHES_KNOWLEDGE` | `HocPhan → KyNangESCO` | `retrieval_score`, `validation_confidence`, `tier` | Học phần truyền thụ trực tiếp một khối kiến thức (`knowledge`). |
| **Ánh xạ năng lực** | `SUPPORTS_SKILL` | `HocPhan → KyNangESCO` | `retrieval_score`, `validation_confidence`, `tier` | Học phần hỗ trợ/củng cố gián tiếp kỹ năng (mức nền tảng). |
| **Ánh xạ năng lực** | `SUPPORTS_KNOWLEDGE` | `HocPhan → KyNangESCO` | `retrieval_score`, `validation_confidence`, `tier` | Học phần hỗ trợ/củng cố gián tiếp kiến thức (mức nền tảng). |
| **Chuẩn ESCO** | `REQUIRES_ESSENTIAL` | `NgheNghiepESCO → KyNangESCO` | `skillType` | Nghề nghiệp đòi hỏi kỹ năng/kiến thức thiết yếu. |
| **Chuẩn ESCO** | `REQUIRES_OPTIONAL` | `NgheNghiepESCO → KyNangESCO` | `skillType` | Nghề nghiệp đòi hỏi kỹ năng/kiến thức tùy chọn. |

---

## 3. Tính Nhất quán Số liệu Đa tầng (`180 → 177` vs `790`)

> **Làm rõ nguyên nhân dễ hiểu nhầm:** Ký hiệu nối tiếp `180 → 177 → 790` gây hiểu nhầm rằng `177` cạnh sau chuẩn hóa lại tăng vọt thành `790`. Thực chất, `790` và `180 → 177` thuộc **hai tầng phạm vi và hai cấu hình xử lý tách biệt** (chiều tập cha $\supset$ tập con ngược lại: đồ thị nền `790` là bối cảnh toàn CTĐT, còn `180 → 177` là đồ thị con chuyên sâu 14 môn Nhóm II.4).

### 3.1. Bảng Đối chiếu theo Phạm vi Học phần, Cấu hình và Trạng thái Chuẩn hóa

| Tầng dữ liệu | Phạm vi học phần | Cấu hình trích xuất | Số cạnh | Cơ cấu chi tiết | Bản chất & Quan hệ chuyển đổi |
| :--- | :--- | :--- | :---: | :--- | :--- |
| **1. Đồ thị nền toàn CTĐT HTTT** | **117 học phần** toàn khung (`52` môn có đề cương qua Cổng lọc Miền) | Phủ rộng toàn CTĐT (đã chuẩn hóa Pillar 1) | **790** | `283` `TEACHES_SKILL`, `225` `TEACHES_KNOWLEDGE`, `11` `SUPPORTS_SKILL`, `271` `SUPPORTS_KNOWLEDGE` | Bối cảnh toàn CTĐT `7480104` (từ **844** cạnh thô khử **54** cặp xung đột). *Riêng 14 môn II.4 trong bản phủ rộng này chiếm 257 cạnh.* |
| **2. Ánh xạ thô (Đồ thị con II.4)** | **14 học phần** chuyên ngành Nhóm II.4 | Pipeline V2 Precision-First *(trước khử trùng)* | **180** | `64` `TEACHES_SKILL`, `53` `TEACHES_KNOWLEDGE`, `15` `SUPPORTS_SKILL`, `48` `SUPPORTS_KNOWLEDGE` | Hợp trực tiếp hai nhánh M4 (`143` cạnh) và M5 (`37` cạnh) trên 14 môn II.4 (nằm trong lát cắt 451 cạnh của bản mở rộng 36 môn). |
| **3. Đồ thị con II.4 chuẩn hóa** | **14 học phần** chuyên ngành Nhóm II.4 *(cùng phạm vi bước 2)* | Pipeline V2 Precision-First *(sau chuẩn hóa Pillar 1)* | **177** | `64` `TEACHES_SKILL`, `53` `TEACHES_KNOWLEDGE`, `15` `SUPPORTS_SKILL`, `45` `SUPPORTS_KNOWLEDGE` | Khử **3 cạnh `SUPPORTS_KNOWLEDGE` trùng** với `TEACHES_KNOWLEDGE` (`TEACHES > SUPPORTS`): `SC6237`–*data mining*, `SC6237`–*data science*, `SC6262`–*object-oriented modelling*. |

### 3.2. Đoạn văn mẫu đưa trực tiếp vào bài báo / phản hồi phản biện

> **Giải trình tính nhất quán số liệu đa tầng của Đồ thị Tri thức.** Ba con số **790**, **180** và **177** không phải ba bước biến đổi tuyến tính trên cùng một tập dữ liệu, mà phản ánh sự tách biệt theo **hai trục độc lập**: *(i) phạm vi học phần – cấu hình lọc* (`790` so với `180/177`) và *(ii) trạng thái chuẩn hóa bản thể học* (`180 → 177`). Cụ thể, con số **790** thuộc **tầng Đồ thị nền toàn CTĐT HTTT (`7480104`)** gồm 117 học phần (52 môn có đề cương vượt Cổng Mật độ Miền $\tau = 0.55$), được sinh theo cấu hình phủ rộng toàn chương trình từ 844 cạnh thô sau khi khử 54 cặp xung đột đa quan hệ (508 `TEACHES_*` và 282 `SUPPORTS_*`). Khi tập trung phân tích **Đồ thị con 14 học phần chuyên ngành nhóm II.4**, hệ thống chạy **Pipeline V2 chế độ Precision-First** (siết ngưỡng xếp hạng và kiểm định trích dẫn nghiêm ngặt hơn so với đồ thị nền phủ rộng, vốn từng ghi nhận 257 cạnh cho cùng 14 môn này) nhằm tối ưu độ tin cậy liên kết. Phép hợp trực tiếp hai nhánh trích xuất độc lập tạo ra **180 cạnh ánh xạ thô ban đầu** (143 cạnh từ luồng `TEACHES` và 37 cạnh từ luồng `SUPPORTS`; cũng chính là phần đóng góp của 14 môn II.4 trong tập 451 cạnh của lát cắt 36 môn khối chuyên ngành). Tiếp theo, áp dụng quy tắc nhất quán bản thể học ($\text{TEACHES} \succ \text{SUPPORTS}$), hệ thống loại bỏ đúng **3 cạnh `SUPPORTS_KNOWLEDGE` trùng lặp** với `TEACHES_KNOWLEDGE` trên cùng cặp học phần–kỹ năng (`SC6237`–*data mining*, `SC6237`–*data science*, `SC6262`–*object-oriented modelling*), thu về **177 quan hệ ánh xạ chuẩn hóa** (117 `TEACHES_*` và 60 `SUPPORTS_*`) với 100% tương thích bản thể học và toàn bộ 177 cạnh đều truy vết khớp tuyệt đối với tập 180 cạnh ban đầu.
