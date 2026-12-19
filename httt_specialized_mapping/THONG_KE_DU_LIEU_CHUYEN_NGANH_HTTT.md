# BÁO CÁO THỐNG KÊ DỮ LIỆU CHUẨN: TỪ RAW ĐẾN CÁC BƯỚC XỬ LÝ
## CHƯƠNG TRÌNH ĐÀO TẠO: HỆ THỐNG THÔNG TIN (MÃ: 7480104) — 36 HỌC PHẦN CHUYÊN NGÀNH
**Phân hệ**: `httt_specialized_mapping` (Đồng bộ chuẩn Pipeline V2)  
**Thời gian hoàn thành**: 2026-11-08  
**Đường dẫn thư mục dự án**: `d:\NCKH_2026\src\httt_specialized_mapping`  
**Thư mục xuất CSV Knowledge Graph**: `d:\NCKH_2026\src\httt_specialized_mapping\data\export\final_kg_export\`

---

## I. SƠ ĐỒ DÒNG CHẢY DỮ LIỆU TỔNG THỂ (DATA FLOW PIPELINE)

```mermaid
flowchart TD
    subgraph S0["GIAI ĐOẠN 0: DỮ LIỆU THÔ (RAW DATA)"]
        A1["CTDT Gốc HTTT 7480104<br/>(117 học phần)"] -->|Lọc bỏ 81 môn đại cương, GDTC, GDQP, TTTN| A2["36 Học phần Chuyên ngành<br/>(144 file JSON đề cương)"]
        B1["ESCO Taxonomy v1.2.1<br/>(Toàn bộ châu Âu)"] -->|Lọc miền ICT/HTTT| B2["ESCO ICT Filtered<br/>(692 Skills + 30 Occupations)"]
    end

    subgraph S1["GIAI ĐOẠN 1: TIỀN XỬ LÝ & EVIDENCE UNITS"]
        A2 --> C1["Layer 00: Parsing & Validation<br/>(36/36 môn hợp lệ)"]
        C1 --> C2["Layer 005: Evidence Builder<br/>(682 Evidence Units)"]
        C2 -->|Lọc nhiễu Boilerplate| C3["671 Active Evidence Units<br/>(Mô tả: 36, Mục tiêu: 142, CLO: 96, Bài học: 403)"]
    end

    subgraph S2["GIAI ĐOẠN 2 & 3: PIPELINE ÁNH XẠ KỸ NĂNG (M4 & M5)"]
        C3 & B2 --> D1["STAGE 1: TEACHES Pipeline (M4)<br/>- 3 kênh: BM25 ∥ FAISS ∥ ESCOXLM-R<br/>- LLM Judge v3 (seed 42, quote ≥ 10)<br/>-> 540 Accepted (442 Primary, 98 Secondary)<br/>-> 180 Abstentions/Rejected"]
        C3 & B2 --> D2["STAGE 2: SUPPORTS Pipeline (M5)<br/>- Trích xuất Support Concepts<br/>- RRF Fusion + Multi-signal Ranking<br/>-> 91 Support Concepts được duyệt<br/>(29 môn có bổ trợ, 7 môn cốt lõi)"]
    end

    subgraph S3["GIAI ĐOẠN 4: THỰC THỂ & QUAN HỆ KNOWLEDGE GRAPH"]
        D1 & D2 --> E1["Entity Extraction (GD1 + GD2 + GD3)<br/>- GD1: 1 Program, 11 Groups, 36 Courses, 142 Objectives, 96 CLOs, 403 Lessons<br/>- GD2: 692 Skills, 30 Occupations, 2,436 Job-Skill edges<br/>- GD3: 302 TEACHES, 149 SUPPORTS, 1,286 HAS_CONCEPT, 5,909 EVIDENCE_FOR"]
        E1 --> E2["Xuất 23 File CSV Chuẩn Neo4j<br/>(2,577 Nodes duy nhất ∥ 11,232 Relationships duy nhất)"]
    end

    subgraph S4["GIAI ĐOẠN 5: ĐÁNH GIÁ CHẤT LƯỢNG (BENCHMARK)"]
        E2 --> F1["Specialized Benchmark HTTT<br/>(8 môn chuyên ngành ∥ 197 mẫu Ground Truth)"]
        F1 --> F2["Kết quả: Precision 86.67% ∥ Recall 66.67% ∥ F1-Score 75.36%"]
    end
```

---

## II. BẢNG THỐNG KÊ CHI TIẾT TỪNG BƯỚC XỬ LÝ

### 1. GIAI ĐOẠN 0: DỮ LIỆU ĐẦU VÀO THÔ (RAW INPUT DATA)

| Hạng mục dữ liệu | Nguồn dữ liệu thô | Số lượng gốc | Quy tắc xử lý / Lọc bỏ | Số lượng sau lọc chuẩn | Ý nghĩa dữ liệu trong nghiên cứu |
| :--- | :--- | :---: | :--- | :---: | :--- |
| **Chương trình đào tạo (CTDT)** | `contract/ctdt/` | 2 CTDT (HTTT + CNTT) | Xóa bỏ CTDT 7480201 (CNTT), chỉ giữ lại duy nhất 1 CTDT HTTT | **1 CTDT** | Chương trình đào tạo ngành Hệ thống thông tin (`7480104`) |
| **Tổng số học phần trong CTDT** | `CTDT_7480104.json` | 117 học phần | Lọc bỏ toàn bộ Khối I (Đại cương), Khối III (GDTC, GDQP, Ngoại ngữ), Khởi nghiệp, Thực tập, Khóa luận | **36 học phần** | 36 môn chuyên ngành thuộc Khối kiến thức giáo dục chuyên nghiệp (`II_1`, `II_2`, `II_3_*`, `II_4_*`) |
| **Thư mục đề cương học phần** | `contract/hoc_phan/` | 69 thư mục | Xóa 33 thư mục đại cương và ngoài chuyên ngành | **36 thư mục** | Mỗi học phần tương ứng 1 thư mục định danh theo mã môn |
| **Tập tin hợp đồng đề cương** | `contract/hoc_phan/*` | 276 file JSON | Đồng bộ 4 file cấu trúc cho 36 môn | **144 file JSON** | Gồm: `__hoc_phan.json`, `__muc_tieu.json`, `__clo.json`, `__bai_hoc.json` |
| **Kỹ năng & Kiến thức ESCO** | ESCO Taxonomy v1.2.1 | 13,890 kỹ năng | Lọc theo ontology domain ICT & phân ngành HTTT | **692 kỹ năng** | Bộ kỹ năng và kiến thức ESCO chuẩn liên quan trực tiếp đến ngành IT |
| **Nghề nghiệp mục tiêu ESCO** | ESCO Taxonomy v1.2.1 | 3,039 nghề nghiệp | Lọc các vị trí việc làm thuộc phân nhóm ICT / Data / System | **30 nghề nghiệp** | Vị trí việc làm chuẩn hóa (Data Analyst, System Architect,...) |
| **Liên kết Nghề - Kỹ năng ESCO** | ESCO Relations v1.2.1 | 135,000+ liên kết | Giữ lại các cạnh giữa 30 nghề và 692 kỹ năng IT | **2,436 liên kết** | Gồm 846 `REQUIRES_ESSENTIAL` và 1,590 `REQUIRES_OPTIONAL` |

---

### 2. GIAI ĐOẠN 1: BÓC TÁCH ĐƠN VỊ BẰNG CHỨNG ĐỀ CƯƠNG (EVIDENCE UNITS)

Trích xuất thông qua `Layer 00 (Ingestion)` và `Layer 005 (Evidence Builder)`:

| Loại bằng chứng (`source_type`) | Nguồn trích xuất từ đề cương | Số lượng trích xuất | Số bị loại bỏ (Boilerplate) | Số lượng hợp lệ đưa vào Pipeline | Trọng số bằng chứng (`evidence_weight`) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **`MO_TA`** | Mô tả tóm tắt học phần trong `__hoc_phan.json` | 36 | 0 | **36** | 1.0 (Trọng số chuẩn ngữ cảnh) |
| **`MUC_TIEU`** | Mục tiêu học phần tổng quát trong `__muc_tieu.json` | 142 | 0 | **142** | 1.2 (Trọng số định hướng đào tạo) |
| **`CLO`** | Chuẩn đầu ra chi tiết trong `__clo.json` | 101 | 5 (trùng lặp) | **96** | 1.5 (Trọng số năng lực cốt lõi) |
| **`BAI_HOC`** | Bài học/chủ đề chi tiết trong `__bai_hoc.json` | 403 | 6 (mục rỗng) | **397** (403 nodes) | 1.1 (Trọng số nội dung giảng dạy) |
| **TỔNG CỘNG** | **Toàn bộ 36 học phần chuyên ngành** | **682** | **11** | **671 units** | — |

---

### 3. GIAI ĐOẠN 2: BÓC TÁCH KỸ NĂNG TRỰC TIẾP (TEACHES PIPELINE - STAGE 1)

Xử lý trên toàn bộ 36 học phần chuyên ngành qua kiến trúc Pipeline V2:
- **Kênh truy xuất (Layer 02 Retrieval)**: BM25 (Sparse) $\parallel$ FAISS Paraphrase-MPNet (Dense) $\parallel$ ESCOXLM-R (Domain-specific).
- **Thẩm định LLM (Layer 05 Verification)**: Prompt `binary-evidence-gated-v3`, kiểm tra trích dẫn chặt chẽ $\ge 10$ ký tự, `seed: 42`, `temperature: 0.0`.

| Chỉ số xử lý | Giá trị thống kê | Ý nghĩa và diễn giải |
| :--- | :---: | :--- |
| **Số học phần xử lý** | **36 / 36** (100%) | Đầy đủ 36 môn chuyên ngành HTTT |
| **Tổng số ứng viên đưa vào LLM Judge** | **720** ứng viên | Trung bình 20 ứng viên hàng đầu được RRF Fusion xếp hạng mỗi môn |
| **Số ứng viên được LLM CHẤP NHẬN (`ACCEPT`)** | **540** kết quả | Chiếm 75.0% tổng số ứng viên đánh giá |
| **Số ứng viên bị TỪ CHỐI / BỎ QUA (`ABSTAIN`)** | **180** kết quả | Chiếm 25.0% (Ghi nhận đầy đủ vào `_abstention_audit.json`) |
| **- Phân loại Primary Tier (Dạy trực tiếp)** | **442** kết quả | Ánh xạ trực tiếp thành quan hệ `TEACHES` |
| **- Phân loại Secondary Tier (Dạy bổ trợ)** | **98** kết quả | Tự động chuyển dịch sang quan hệ `SUPPORTS` theo chuẩn V2 |

---

### 4. GIAI ĐOẠN 3: BÓC TÁCH KỸ NĂNG BỔ TRỢ (SUPPORTS PIPELINE - STAGE 2)

Xử lý trích xuất kỹ năng tiền đề / nền tảng hỗ trợ cho môn học:

| Chỉ số xử lý | Giá trị thống kê | Ý nghĩa và diễn giải |
| :--- | :---: | :--- |
| **Số học phần xử lý** | **36 / 36** (100%) | Đầy đủ 36 môn chuyên ngành HTTT |
| **Số học phần có sinh kỹ năng bổ trợ hợp lệ** | **29 học phần** | Các môn yêu cầu kỹ năng nền tảng (Lập trình, Phân tích, Mạng,...) |
| **Số học phần thuần túy cốt lõi (Không có bổ trợ)** | **7 học phần** | Gồm: `IT6202_BS`, `IT6203_BS`, `IT6218`, `SC6211`, `SC6212`, `SC6224`, `SC6265` |
| **Tổng số kỹ năng/kiến thức bổ trợ được duyệt** | **91** kết quả | Lưu tại `data/03_processed/data_support_skill/` |

---

### 5. GIAI ĐOẠN 4: THỐNG KÊ ĐỒ THỊ TRI THỨC HOÀN CHỈNH (FINAL KNOWLEDGE GRAPH - 23 CSVs)

Toàn bộ dữ liệu sau khi kết hợp GD1 (Contract), GD2 (ESCO), GD3 (Mapping) và loại trừ trùng lặp được xuất tại `data/export/final_kg_export/`.

#### 5.1. BẢNG THỐNG KÊ THỰC THỂ (NODES - 9 FILE CSV)

| STT | Tập tin CSV | Nhãn Node (Neo4j) | Khóa chính (`ID`) | Số lượng Nodes | Tỷ lệ (%) | Mô tả vai trò trong Đồ thị Tri thức |
| :---: | :--- | :--- | :--- | :---: | :---: | :--- |
| 1 | `ConceptTag.csv` | `ConceptTag` | `normalized` | **1,166** | 45.25% | Nhãn khái niệm/thuật ngữ kỹ thuật bóc tách từ đề cương |
| 2 | `Skill.csv` | `Skill` | `skill_uri` | **692** | 26.85% | Kỹ năng & kiến thức ESCO phân loại theo khung tham chiếu châu Âu |
| 3 | `Lesson.csv` | `Lesson` | `lesson_id` | **403** | 15.64% | Bài học / chủ đề giảng dạy chi tiết theo tuần của 36 môn |
| 4 | `CourseObjective.csv`| `CourseObjective`| `mucTieu_id` | **142** | 5.51% | Mục tiêu tổng quát của học phần (Kiến thức, Kỹ năng, Thái độ) |
| 5 | `CLO.csv` | `CLO` | `clo_id` | **96** | 3.73% | Chuẩn đầu ra học phần (Course Learning Outcomes) |
| 6 | `Course.csv` | `Course` | `ma_hoc_phan` | **36** | 1.40% | **Đúng 36 học phần chuyên ngành HTTT** (0 môn đại cương) |
| 7 | `Occupation.csv` | `Occupation` | `occupation_uri`| **30** | 1.16% | Vị trí nghề nghiệp IT mục tiêu theo ESCO |
| 8 | `CourseGroup.csv` | `CourseGroup` | `group_id` | **11** | 0.43% | Nhóm học phần chuyên môn (`II_1`, `II_2`, `II_3_*`, `II_4_*`) |
| 9 | `Program.csv` | `Program` | `ma_ctdt` | **1** | 0.04% | **Chương trình đào tạo Hệ thống thông tin (Mã 7480104)** |
| | **TỔNG CỘNG NODES**| | | **2,577** | **100.0%** | **2,577 Thực thể duy nhất sẵn sàng nạp vào Neo4j** |

#### 5.2. BẢNG THỐNG KÊ QUAN HỆ (RELATIONSHIPS - 14 FILE CSV)

| STT | Tập tin CSV | Loại quan hệ (`Type`) | Node nguồn (`Source`) | Node đích (`Target`) | Số lượng quan hệ | Ý nghĩa ngữ nghĩa trong đồ thị |
| :---: | :--- | :--- | :--- | :--- | :---: | :--- |
| 1 | `rel_EVIDENCE_FOR.csv` | `EVIDENCE_FOR` | `ConceptTag` | `Skill` | **5,909** | Khái niệm trong đề cương làm minh chứng ngữ nghĩa cho kỹ năng ESCO |
| 2 | `rel_REQUIRES_OPTIONAL.csv` | `REQUIRES_OPTIONAL`| `Occupation` | `Skill` | **1,590** | Nghề nghiệp yêu cầu kỹ năng/kiến thức tùy chọn (Optional) |
| 3 | `rel_HAS_CONCEPT.csv` | `HAS_CONCEPT` | `Course` | `ConceptTag` | **1,286** | Học phần giảng dạy / đề cập đến khái niệm kỹ thuật |
| 4 | `rel_REQUIRES_ESSENTIAL.csv`| `REQUIRES_ESSENTIAL`| `Occupation` | `Skill` | **846** | Nghề nghiệp bắt buộc phải có kỹ năng/kiến thức cốt lõi (Essential) |
| 5 | `rel_SUPPORTS_CLO.csv` | `SUPPORTS_CLO` | `Lesson` | `CLO` | **437** | Bài học phục vụ đạt được chuẩn đầu ra học phần |
| 6 | `rel_HAS_LESSON.csv` | `HAS_LESSON` | `Course` | `Lesson` | **403** | Học phần bao gồm các bài học chi tiết |
| 7 | `rel_TEACHES_SKILL.csv` | `TEACHES_SKILL` | `Course` | `Skill` | **169** | **Học phần trực tiếp đào tạo kỹ năng (Skills/Competences)** |
| 8 | `rel_HAS_OBJECTIVE.csv` | `HAS_OBJECTIVE` | `Course` | `CourseObjective`| **142** | Học phần thiết lập các mục tiêu đào tạo |
| 9 | `rel_TEACHES_KNOWLEDGE.csv`| `TEACHES_KNOWLEDGE`| `Course` | `Skill` | **133** | **Học phần trực tiếp truyền thụ khối kiến thức (Knowledge)** |
| 10 | `rel_SUPPORTS_KNOWLEDGE.csv`| `SUPPORTS_KNOWLEDGE`| `Course` | `Skill` | **114** | **Học phần hỗ trợ / củng cố kiến thức nền tảng** |
| 11 | `rel_HAS_CLO.csv` | `HAS_CLO` | `Course` | `CLO` | **96** | Học phần quy định các chuẩn đầu ra cần đạt |
| 12 | `rel_BELONGS_TO.csv` | `BELONGS_TO` | `Course` | `CourseGroup` | **36** | Học phần chuyên ngành thuộc về nhóm học phần chuyên nghiệp |
| 13 | `rel_HAS_COURSE.csv` | `HAS_COURSE` | `Program` | `Course` | **36** | **CTDT HTTT (7480104) quản lý danh mục 36 môn chuyên ngành** |
| 14 | `rel_SUPPORTS_SKILL.csv` | `SUPPORTS_SKILL` | `Course` | `Skill` | **35** | **Học phần hỗ trợ rèn luyện kỹ năng thực hành bổ trợ** |
| | **TỔNG CỘNG QUAN HỆ** | | | | **11,232** | **11,232 Quan hệ duy nhất đã được kiểm chứng tính nhất quán** |

#### 5.3. TỔNG HỢP THEO PHÂN LỚP QUAN HỆ NGỮ NGHĨA

1. **Cấu trúc Đề cương & Chương trình đào tạo (Curriculum Structure)**:
   - `HAS_COURSE` (36) + `BELONGS_TO` (36) + `HAS_OBJECTIVE` (142) + `HAS_CLO` (96) + `HAS_LESSON` (403) + `SUPPORTS_CLO` (437) = **1,150 quan hệ** (10.24%).
2. **Ánh xạ Năng lực Học phần - Kỹ năng ESCO (Course-to-Skill Mapping)**:
   - Giảng dạy trực tiếp: `TEACHES_SKILL` (169) + `TEACHES_KNOWLEDGE` (133) = **302 quan hệ**.
   - Bổ trợ/Nền tảng: `SUPPORTS_SKILL` (35) + `SUPPORTS_KNOWLEDGE` (114) = **149 quan hệ**.
   - **Tổng cộng**: **451 quan hệ năng lực cốt lõi** (4.02%).
3. **Cơ chế Minh chứng & Yêu cầu Thị trường Lao động (Evidence & Labor Market)**:
   - `HAS_CONCEPT` (1,286) + `EVIDENCE_FOR` (5,909) = **7,195 quan hệ minh chứng** (64.06%).
   - `REQUIRES_ESSENTIAL` (846) + `REQUIRES_OPTIONAL` (1,590) = **2,436 quan hệ nghề nghiệp** (21.69%).

---

### 6. GIAI ĐOẠN 5: ĐÁNH GIÁ CHẤT LƯỢNG TRÊN BENCHMARK CHUYÊN NGÀNH

- **Tập dữ liệu Ground Truth**: `gold_dataset_httt_specialized.csv` (Đã loại bỏ 2 môn đại cương `BS6019_BS` và `BS6042_BS`).
- **Quy mô**: 8 học phần chuyên ngành, **197 mẫu vàng** (117 nhãn CÓ / 80 nhãn KHÔNG).

| Mã HP | Tên học phần chuyên ngành | Số mẫu | Gold CÓ | TP | FP | FN | TN | Precision | Recall | F1-Score | Accuracy |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **IT6204** | Phân tích và thiết kế hệ thống | 21 | 17 | 10 | 0 | 7 | 4 | **100.0%** | 58.8% | **74.1%** | 66.7% |
| **IT6218** | Hệ quản trị cơ sở dữ liệu | 32 | 14 | 11 | 3 | 3 | 15 | 78.6% | 78.6% | **78.6%** | 81.2% |
| **SC6013** | Quản lý dự án CNTT | 23 | 21 | 14 | 0 | 7 | 2 | **100.0%** | 66.7% | **80.0%** | 69.6% |
| **SC6200** | Mã hóa an toàn | 26 | 19 | 8 | 1 | 11 | 6 | 88.9% | 42.1% | 57.1% | 53.8% |
| **SC6206** | Cơ sở dữ liệu | 17 | 11 | 11 | 0 | 0 | 6 | **100.0%** | **100.0%** | **100.0%** | **100.0%** |
| **SC6229** | Hệ quản trị DN điện tử | 28 | 12 | 4 | 0 | 8 | 16 | **100.0%** | 33.3% | 50.0% | 71.4% |
| **SC6237** | Phân tích dữ liệu lớn | 27 | 13 | 12 | 2 | 1 | 12 | 85.7% | 92.3% | **88.9%** | 88.9% |
| **SC6241** | Kiểm thử phần mềm | 23 | 10 | 8 | 6 | 2 | 7 | 57.1% | 80.0% | 66.7% | 65.2% |
| **TỔNG** | **TOÀN BỘ TẬP BENCHMARK** | **197** | **117** | **78** | **12** | **39** | **68** | **86.67%** | **66.67%** | **75.36%** | **74.11%** |

#### SO SÁNH VỚI BASELINE CŨ:
- **Precision**: 86.67% vs Baseline 90.38% (do Baseline chỉ đoán 52 mẫu "chắc ăn" và bỏ sót hơn 60% kỹ năng thực tế).
- **Recall**: **66.67% vs Baseline 40.17%** (**Tăng vọt +26.50%** 🚀, tìm được thêm 31 kỹ năng đúng).
- **F1-Score**: **75.36% vs Baseline 55.62%** (**Tăng vọt +19.74%** 🚀).
- **Accuracy**: **74.11% vs Baseline 61.93%** (**Tăng vọt +12.18%** 🚀).

