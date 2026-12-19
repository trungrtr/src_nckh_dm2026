# Chi tiết Cấu trúc Knowledge Graph (Neo4j)

Dưới đây là chi tiết toàn bộ cấu trúc sơ đồ Knowledge Graph (Neo4j) của dự án, bao gồm danh sách các thực thể (Nodes), các mối quan hệ (Relationships) và toàn bộ các thuộc tính (Properties) đi kèm tương ứng:

## 1. Danh sách các Thực thể (Nodes) & Thuộc tính

| Tên Node (Label) | Ý nghĩa | Các thuộc tính (Properties) |
| :--- | :--- | :--- |
| **`ChuongTrinhDaoTao`** | Chương trình đào tạo (Ví dụ: HTTT) | `ma_ctdt` (Khóa chính), `ten_ctdt`, `bac_dao_tao`, `phien_ban` |
| **`NhomHocPhan`** | Nhóm môn học (Cơ sở ngành, Chuyên ngành, Tự chọn...) | `group_id` (Khóa chính), `ten_nhom_vi`, `ten_nhom_en`, `loai_nhom`, `tin_chi_yeu_cau`, `parent_group_id`, `ma_ctdt` |
| **`HocPhan`** | Môn học cụ thể | `ma_hoc_phan` (Khóa chính), `ten_vi`, `ten_en`, `so_tin_chi_tong`, `tin_chi_ly_thuyet`, `tin_chi_thuc_hanh_thi_nghiem`, `tin_chi_tieu_luan`, `tin_chi_bai_tap_lon`, `tin_chi_do_an_mon_hoc`, `tin_chi_thuc_tap`, `mo_ta_tom_tat`, `hoc_ky_goi_y`, `loai_hoc_phan` |
| **`MucTieuHocPhan`** | Mục tiêu của môn học | `mucTieu_id` (Khóa chính), `loai_muc_tieu` (Kiến thức/Kỹ năng/Tự chủ), `ma_muc_tieu` (G1, G2...), `noi_dung` |
| **`CLO`** | Chuẩn đầu ra của môn học (Course Learning Outcomes) | `clo_id` (Khóa chính), `ma_cdr_goc` (CLO1, CLO2...), `noi_dung`, `pi_so` (Array), `muc_do` (Array) |
| **`Bai`** | Từng bài học / chương cụ thể trong môn học | `lesson_id` (Khóa chính), `so_thu_tu`, `ten_bai`, `noi_dung_tom_tat`, `gio_truc_tiep`, `gio_truc_tuyen`, `gio_tu_hoc`, `hinh_thuc_day_hoc` (Array) |
| **`KyNangESCO`** | Khái niệm kỹ năng theo chuẩn ESCO | `skill_uri` (Khóa chính), `preferred_label`, `alternative_labels` (Array), `description`, `skill_type`, `broader_skill_uri` |
| **`NgheNghiepESCO`** | Khái niệm nghề nghiệp theo chuẩn ESCO | `occupation_uri` (Khóa chính), `preferred_label`, `alternative_labels` (Array), `description` |
| **`ConceptTag`** | Từ khóa nguyên gốc (Evidence Mention) trích xuất bằng AI từ đề cương | `normalized` (Khóa chính - text đã chuẩn hoá), `text` (văn bản gốc), `loai` (teach/support) |

---

## 2. Danh sách các Quan hệ (Relationships) & Thuộc tính

| Tên Quan hệ (Relationship) | Hướng | Ý nghĩa | Thuộc tính trên Quan hệ (Edge Properties) |
| :--- | :--- | :--- | :--- |
| **`CO_HOC_PHAN`** | `(ChuongTrinhDaoTao) -> (HocPhan)` | CTĐT bao gồm các môn học nào | *(không có)* |
| **`THUOC_NHOM`** | `(HocPhan) -> (NhomHocPhan)` | Phân loại môn học vào nhóm | *(không có)* |
| **`CO_MUC_TIEU`** | `(HocPhan) -> (MucTieuHocPhan)` | Môn học hướng tới các mục tiêu | *(không có)* |
| **`CO_CLO`** | `(HocPhan) -> (CLO)` | Môn học chứa các chuẩn đầu ra | *(không có)* |
| **`CO_BAI`** | `(HocPhan) -> (Bai)` | Môn học bao gồm các bài học chi tiết | *(không có)* |
| **`HO_TRO_CLO`** | `(Bai) -> (CLO)` | Bài học này giúp sinh viên đạt được CLO nào | *(không có)* |
| **`HO_TRO_MUC_TIEU`** | `(CLO) -> (MucTieuHocPhan)` | CLO này đáp ứng được Mục tiêu nào của môn học | *(không có)* |
| **`TIEN_QUYET` / `HOC_TRUOC`** | `(HocPhan) -> (HocPhan)` | Môn B phải học trước môn A | `is_explicitly_empty`, `source` |
| **`SONG_HANH` / `TUONG_DUONG`** | `(HocPhan) -> (HocPhan)` | Môn học có tính chất song hành / tương đương | `confidence`, `method` |
| **`TEACHES_SKILL`** | `(HocPhan) -> (KyNangESCO)` | Môn học trang bị **kỹ năng chuyên môn** (Từ luồng M4) | `retrieval_score`, `rerank_score`, `validation_confidence`, `evidence_sources` (Array), `matched_mentions` (Array), `llm_reasoning`, `tier` |
| **`TEACHES_KNOWLEDGE`** | `(HocPhan) -> (KyNangESCO)` | Môn học cung cấp **kiến thức chuyên môn** (Từ luồng M4) | *(giống TEACHES_SKILL)* |
| **`SUPPORTS_SKILL` / `_KNOWLEDGE`** | `(HocPhan) -> (KyNangESCO)` | Môn học giúp củng cố **kỹ năng nền tảng/mềm** (Từ luồng M5) | `evidence_sources` (Array), `matched_mentions` (Array), `llm_reasoning`, `validation_confidence` |
| **`REQUIRES_ESSENTIAL`** | `(NgheNghiepESCO) -> (KyNangESCO)` | Nghề nghiệp ESCO yêu cầu thiết yếu kỹ năng này (essential) | (không có — loại quan hệ đã mã hóa mức yêu cầu) |
| **`REQUIRES_OPTIONAL`** | `(NgheNghiepESCO) -> (KyNangESCO)` | Nghề nghiệp ESCO yêu cầu tùy chọn kỹ năng này (optional) | (không có — loại quan hệ đã mã hóa mức yêu cầu) |
| **`HAS_CONCEPT`** | `(HocPhan) -> (ConceptTag)` | Đề cương của môn học chứa cụm từ khoá thực tế nào | `role` (ví dụ: teach, support), `source_evidence_ids` (Array) |
| **`EVIDENCE_FOR`** | `(ConceptTag) -> (KyNangESCO)` | Từ khoá nguyên gốc được suy luận tương đương với chuẩn ESCO nào | `confidence`, `pipeline_source` (Từ M4 hay M5) |
