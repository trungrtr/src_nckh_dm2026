# BÁO CÁO TOÀN CẢNH QUY TRÌNH HỆ THỐNG VÀ DÒNG CHẢY DỮ LIỆU
## ĐỀ TÀI NCKH 2026: XÂY DỰNG ĐỒ THỊ TRI THỨC ĐÀO TẠO, BÙ ĐẮP NĂNG LỰC NGHỀ NGHIỆP COMPGCN VÀ GỢI Ý HỌC PHẦN

---

### 1. TỔNG QUAN HỆ THỐNG VÀ ĐỊNH VỊ BÀI TOÁN

Nghiên cứu giải quyết bài toán cốt lõi: Làm thế nào để tự động hóa và tối ưu hóa việc cá nhân hóa lộ trình học tập của sinh viên đại học gắn liền với yêu cầu năng lực thực tế của thị trường lao động. Hệ thống gồm 4 giai đoạn liên hoàn:

| Phân hệ | Tên thành phần | Nhiệm vụ cốt lõi | Quy mô dữ liệu chính |
| :--- | :--- | :--- | :--- |
| **Giai đoạn 1** | Xây dựng Đồ thị Tri thức Nền | Trích xuất CTĐT, đề cương chi tiết và ánh xạ kỹ năng chuẩn Châu Âu ESCO | 129 môn học, 4,203 Nodes, 14,118 Triples |
| **Giai đoạn 2** | Thẩm định Chuyên gia Độc lập | Kiểm định khoa học tập liên kết với sự tham gia của 2 chuyên gia con người | 10 môn benchmark, 233 cặp, Kappa = 0.644, Precision = 85.7% |
| **Giai đoạn 3** | Học sâu Đồ thị (CompGCN) | Dự đoán liên kết tiềm ẩn đa quan hệ trong không gian số phức RotatE | +1,136 cạnh tiềm ẩn mới, mở rộng đồ thị lên 15,200 Triples |
| **Giai đoạn 4** | Hệ thống Gợi ý Cá nhân hóa | Phân tích khoảng trống kỹ năng (Skill Gap) và sắp xếp lộ trình theo ràng buộc topo | Gợi ý gói môn học tối ưu từng kỳ kèm báo cáo giải thích minh bạch |

> **Định nghĩa Toán học Đồ thị Tri thức Không đồng nhất (HKG)**:  
> Đồ thị $\mathcal{G} = (\mathcal{V}, \mathcal{E}, \mathcal{R})$ gồm:  
> • **Tập đỉnh $\mathcal{V}$ (Nodes)**: 9 loại thực thể (`Program`, `CourseGroup`, `Course`, `CourseObjective`, `CLO`, `Lesson`, `Skill`, `Occupation`, `ConceptTag`).  
> • **Tập cạnh $\mathcal{E}$ (Edges)**: 15,200 cạnh liên kết phản ánh cấu trúc đào tạo và quan hệ năng lực.  
> • **Tập quan hệ $\mathcal{R}$ (Relations)**: 16 loại quan hệ học thuật và ánh xạ nghề nghiệp.

---

### 2. GIAI ĐOẠN 1: XÂY DỰNG ĐỒ THỊ TRI THỨC NỀN & ÁNH XẠ ESCO

#### 2.1. Phân bổ và cơ cấu học phần
- Tổng 129 học phần hợp nhất từ 2 CTĐT (HTTT `7480104` - 117 môn; CNTT `7480201` - 116 môn).
- **72 học phần có đề cương chi tiết**: Trích xuất thành công 100% Mô tả, Bài học (860 bài) và Chuẩn đầu ra (252 CLO).
- **57 học phần đại cương (Non-IT)**: Giáo dục thể chất (32), Quốc phòng (4), Ngoại ngữ (20), Khởi nghiệp (1) chỉ quản lý trong khung CTĐT do nhà trường ban hành.
- **104 môn chung** cả 2 ngành; **13 môn đặc thù HTTT**; **12 môn đặc thù CNTT**.

#### 2.2. Bảng thống kê quy mô Đồ thị Tri thức Nền (Neo4j Aura)
- **4,203 Thực thể (Nodes)**:
  - `ConceptTag`: 1,799
  - `Lesson` (Bài học): 860
  - `Skill` (Kỹ năng ESCO): 692
  - `CourseObjective` (Mục tiêu): 360
  - `CLO` (Chuẩn đầu ra): 252
  - `Course` (Học phần): 129
  - `CourseGroup` (Nhóm môn): 79
  - `Occupation` (Nghề nghiệp ESCO): 30
  - `Program` (CTĐT): 2
- **14,118 Quan hệ (Triples)**:
  - `HAS_CONCEPT` (2,053) + `EVIDENCE_FOR` (6,428) = 8,481 cạnh ngữ nghĩa vi mô
  - Cấu trúc đào tạo & đề cương: 2,698 cạnh (`HAS_COURSE`, `BELONGS_TO`, `HAS_LESSON`, `HAS_CLO`, `HAS_OBJECTIVE`, `SUPPORTS_CLO`, `PREREQUISITE`, `LEARN_BEFORE`)
  - Yêu cầu nghề nghiệp ESCO: 2,436 cạnh (`REQUIRES_ESSENTIAL` 846, `REQUIRES_OPTIONAL` 1,590)
  - Ánh xạ Học phần - Kỹ năng ESCO chuẩn tắc: **563 cạnh** (`214 TEACHES_SKILL`, `164 TEACHES_KNOWLEDGE`, `28 SUPPORTS_SKILL`, `157 SUPPORTS_KNOWLEDGE`)

---

### 3. GIAI ĐOẠN 2: THẨM ĐỊNH CHUYÊN GIA & PHÂN TÍCH CON SỐ 14% LỖI

#### 3.1. Thiết kế quy trình thẩm định 2 chuyên gia độc lập
- **Thành phần**: 2 Chuyên gia độc lập (giảng viên CNTT/HTTT > 5 năm kinh nghiệm) và 1 Trưởng nhóm thẩm định (Lead Adjudicator).
- **Tập kiểm thử**: 10 học phần đại diện 3 tầng (233 cặp liên kết).
- **Đánh giá mù (Blind Review)**: 2 chuyên gia chấm độc lập 1 (CÓ) hoặc 0 (KHÔNG).
- **Độ đồng thuận**: 194 cặp đồng thuận tuyệt đối (83.26%). Hệ số **Cohen's Kappa $\kappa = 0.6440$** (mức Substantial Agreement).
- **Hội chẩn (Adjudication)**: 39 cặp bất đồng (16.74%) được hội chẩn cùng Lead Adjudicator, mở toàn văn đề cương để chốt nhãn chuẩn (`gold_dataset_final.csv`).

#### 3.2. Ma trận nhầm lẫn (Confusion Matrix) và Bản chất con số 14%

| Chỉ số | Giá trị | Công thức | Ý nghĩa |
| :--- | :---: | :---: | :--- |
| **True Positives (TP)** | **78** | Model=1, Expert=1 | Số liên kết đúng được mô hình phát hiện chính xác |
| **False Positives (FP)** | **13** | Model=1, Expert=0 | Số liên kết sai mà mô hình gán nhầm (Nhiễu) |
| **False Negatives (FN)** | **56** | Model=0, Expert=1 | Số liên kết đúng bị mô hình bỏ sót |
| **True Negatives (TN)** | **86** | Model=0, Expert=0 | Số liên kết không liên quan được từ chối đúng |
| **Precision** | **85.71% (~86%)** | $TP / (TP + FP) = 78 / 91$ | Tỷ lệ liên kết do mô hình đưa ra là chuẩn xác |
| **Tỷ lệ lỗi ($1 - P$)** | **14.29% (~14%)** | $FP / (TP + FP) = 13 / 91$ | Tỷ lệ sai sót của mô hình cần chuyên gia lọc bỏ |
| **Recall** | **58.21%** | $TP / (TP + FN) = 78 / 134$ | Tỷ lệ kỹ năng thực tế được mô hình bao phủ |
| **F1-Score** | **69.33%** | $2PR / (P + R)$ | Điểm điều hòa cân bằng giữa Precision và Recall |

#### 3.3. Phân loại 13 lỗi False Positive (FP) và 3 ví dụ thực tế
1. **Bẫy từ khóa bề mặt / Đa nghĩa (38.5% - 5/13 lỗi)**:
   - *Ví dụ*: Môn PTTK Hệ thống (`IT6204`) vẽ sơ đồ UML $\rightarrow$ LLM gán nhầm sang `deliver visual presentation of data` (trực quan hóa dữ liệu thống kê). Chuyên gia bác bỏ vì vẽ sơ đồ phần mềm khác với vẽ biểu đồ thống kê.
2. **Kỹ năng vượt quá phạm vi môn học (38.5% - 5/13 lỗi)**:
   - *Ví dụ*: Môn Nhập môn NCKH (`BS6019`) có xử lý bảng số liệu bài tập lớn $\rightarrow$ LLM gán sang `manage research data`. Chuyên gia bác bỏ vì chuẩn ESCO đòi hỏi năng lực quản trị dữ liệu khoa học mở cấp viện/trường.
3. **Nhầm lẫn ranh giới chuyên ngành (23.0% - 3/13 lỗi)**:
   - *Ví dụ*: Môn Kiểm thử phần mềm (`SC6241`) có 1 tiết giới thiệu bảo mật web $\rightarrow$ LLM gán sang `perform ICT security testing`. Chuyên gia bác bỏ vì chuẩn ESCO yêu cầu năng lực kiểm thử thâm nhập (Penetration Testing) thuộc chuyên ngành An toàn thông tin.

---

### 4. GIAI ĐOẠN 3: BÙ ĐẮP TRI THỨC BẰNG HỌC SÂU ĐỒ THỊ (COMPGCN)

- **Biểu diễn đặc trưng**: SBERT 384d (text) + One-hot (loại đỉnh) + MinMax (tín chỉ, kỳ học).
- **CompGCN Encoder**: Nhúng đồng thời cả vector nút láng giềng và vector loại quan hệ qua toán tử hợp thành phi tham số (Non-parametric Composition Operator).
- **RotatE Decoder**: Mô hình hóa quan hệ như phép xoay trong không gian số phức $\mathbb{C}^d$, bắt trọn các tính chất đối xứng, bất đối xứng và bắc cầu.
- **Thực nghiệm**: 5-Fold Cross Validation + Negative Sampling (1:3 và 1:5).
- **Kết quả**: Dự đoán thêm **1,136 liên kết tiềm ẩn mới** (`predicted: true`), nâng tổng quy mô đồ thị lên **15,200 Triples**.

---

### 5. GIAI ĐOẠN 4: HỆ THỐNG GỢI Ý HỌC PHẦN ĐỊNH HƯỚNG NGHỀ NGHIỆP

1. **Phân tích Khoảng trống Kỹ năng (Skill Gap Analysis - R2/R3)**: Trích xuất kỹ năng thiết yếu của nghề mục tiêu trừ đi kỹ năng sinh viên đã tích lũy $\rightarrow$ Tập kỹ năng còn thiếu $\mathcal{S}_{gap}$.
2. **Xếp hạng Môn học Bù đắp (Career Relevance Scoring)**: Chấm điểm môn học theo độ phủ $\mathcal{S}_{gap}$, ưu tiên TEACHES > SUPPORTS và cạnh quan sát > cạnh dự đoán CompGCN.
3. **Ràng buộc Học thuật & Sắp thứ tự Topo (Topological Prerequisite Solver)**: Tự động truy vết và kéo các môn tiên quyết chưa học vào lộ trình, sắp xếp thứ tự học kỳ hợp lệ (15-20 tín chỉ/kỳ).
4. **Đầu ra Minh bạch (Explainable Recommendation)**: Cung cấp lộ trình học tập cá nhân hóa kèm bằng chứng dẫn chứng trực tiếp từ bài học và chuẩn đầu ra của môn học.
