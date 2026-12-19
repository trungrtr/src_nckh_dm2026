# Báo cáo Thực nghiệm Đối chiếu Ngôn ngữ Đồ thị Tri thức: Full Tiếng Anh vs. Full Tiếng Việt trên Mô hình CompGCN (NCKH 2026)

## 1. Mục tiêu và Thiết kế Thực nghiệm Công bằng (Fair 1-to-1 Experimental Design)

Thực nghiệm này đánh giá tác động của **ngôn ngữ biểu diễn Đồ thị Tri thức (Full English vs. Full Vietnamese)** lên hiệu quả dự đoán liên kết năng lực đào tạo – kỹ năng nghề nghiệp ESCO trên 4 kiến trúc: **SBERT (Zero-Shot)**, **HeteroSAGE**, **R-GCN** và **CompGCN + RotatE**.

Để đảm bảo tính khách quan tuyệt đối (cô lập duy nhất biến độc lập là **Ngôn ngữ dữ liệu & Schema**), toàn bộ các yếu tố cấu trúc và siêu tham số được giữ bất biến 100%:
1. **Dịch thuật chuyên ngành & Việt hóa toàn diện Schema (`dataset_vi/`)**:
   - Dịch toàn bộ **692 thực thể `KyNangESCO`** (`ten_ky_nang`, `mo_ta`, `ten_thay_the`, `ten_an`), **30 `NgheNghiepESCO`**, và **1.799 `TheKhaiNiem`** từ tiếng Anh sang tiếng Việt học thuật ngành CNTT/HTTT bằng `gemini-3.1-flash-lite` (`temperature = 0.0`, kiểm định 0% ô rỗng).
   - Trích xuất 100% văn bản tiếng Việt gốc của đề cương đại học Việt Nam cho **`HocPhan`** (`ten_hoc_phan`, `mo_ta_tom_tat`), **`ChuanDauRa`** (`noi_dung`), **`MucTieuHocPhan`** (`noi_dung`) và **`BaiHoc`** (`ten_bai_hoc`).
   - Việt hóa toàn bộ **tên thực thể**, **tên quan hệ** (bao gồm cả 9 quan hệ xuôi và 9 quan hệ nghịch đảo `NGUOC_*`), **tên cột thuộc tính** và **giá trị phân loại** (song ánh 1-1).
2. **Đối xứng cấu trúc đồ thị & tập chia 5-Fold (`torch.equal == True`)**:
   - Cùng quy mô đồ thị con chuyên ngành CNTT/HTTT: **3.784 nút** (6 loại thực thể), **10.149 cạnh xuôi** (**20.298 cạnh hai chiều** trên 18 kiểu quan hệ), cùng số chiều đặc trưng đầu vào trên từng loại nút (`HocPhan: 391`, `ChuanDauRa: 385`, `MucTieuHocPhan: 388`, `BaiHoc: 387`, `TheKhaiNiem: 389`, `KyNangESCO: 393`).
   - Đã kiểm định tự động bằng mã lệnh: toàn bộ chỉ số nút `0..N-1` và mọi cặp cạnh Dương/Âm thuộc `Train / Val / Test / Message-Passing` trên cả **5 Folds** khớp **100,0% bit-for-bit** giữa bản Tiếng Anh và bản Tiếng Việt.
3. **Cùng bộ mã hóa câu & siêu tham số GNN**:
   - Bộ nhúng văn bản: `paraphrase-multilingual-MiniLM-L12-v2` (384 chiều).
   - Kiến trúc & huấn luyện: `hidden_dim = 128`, `num_layers = 2`, `dropout = 0.3`, `RotatE (gamma = 9.0)`, `Adam (lr = 0.001, weight_decay = 1e-4)`, `max_epochs = 300`, `patience = 50`, giao thức **Anti-Cherry-Picking** (`CANDIDATE_SEEDS = [42, 123, 456, 789, 2026]`).

---

## 2. Bảng Ánh xạ Việt hóa Toàn diện Schema Đồ thị Tri thức

### 2.1. Thực thể (Entities) & Thuộc tính Cốt lõi
| Thực thể Gốc (EN/Mixed) | Thực thể Việt hóa (`dataset_vi/`) | Số nút (Full / Subgraph GNN) | Các thuộc tính Việt hóa tiêu biểu |
| :--- | :--- | :---: | :--- |
| `HocPhan` | `HocPhan` (`HocPhan.csv`) | 129 / **59** | `ma_hoc_phan`, `ten_hoc_phan`, `mo_ta_tom_tat`, `so_tin_chi_tong`, `hoc_ky_goi_y`, `loai_hoc_phan` (`bat_buoc`, `tu_chon`) |
| `CLO` | `ChuanDauRa` (`ChuanDauRa.csv`) | 252 / **185** | `ma_chuan_dau_ra`, `ma_cdr_goc`, `noi_dung`, `chi_so_pi`, `muc_do_nang_luc` (`gioi_thieu`, `giang_day`, `su_dung`...) |
| `MucTieuHocPhan` | `MucTieuHocPhan` (`MucTieuHocPhan.csv`) | 360 / **314** | `ma_dinh_danh_muc_tieu`, `ma_muc_tieu`, `noi_dung`, `loai_muc_tieu` (`ky_nang`, `kien_thuc`, `tu_chu_va_trach_nhiem`...) |
| `Bai` | `BaiHoc` (`BaiHoc.csv`) | 860 / **735** | `ma_bai_hoc`, `so_thu_tu`, `ten_bai_hoc`, `noi_dung_tom_tat` |
| `ConceptTag` | `TheKhaiNiem` (`TheKhaiNiem.csv`) | 1.799 / **1.799** | `ma_khai_niem`, `khai_niem_chuan_hoa`, `ten_khai_niem`, `loai_khai_niem` (`trich_xuat_truc_tiep`, `nen_tang`, `nhan_thuc`...) |
| `KyNangESCO` | `KyNangESCO` (`KyNangESCO.csv`) | 692 / **692** | `ma_uri_ky_nang`, `ten_ky_nang`, `mo_ta`, `ten_thay_the`, `ten_an`, `phan_loai_ky_nang` (`ky_nang_nang_luc`, `kien_thuc`), `muc_do_tai_su_dung` (`dac_thu_nganh`, `lien_nganh`...) |
| `NgheNghiepESCO` *(mở rộng)* | `NgheNghiepESCO` (`NgheNghiepESCO.csv`) | 30 / — | `ma_uri_nghe_nghiep`, `ten_nghe_nghiep`, `chuc_danh_cong_viec`, `mo_ta`, `ten_thay_the`, `nhom_isco` |
| `ChuongTrinhDaoTao`, `NhomHocPhan` | `ChuongTrinhDaoTao`, `NhomHocPhan` | 2, 79 / — | `ma_ctdt`, `ten_ctdt`, `ma_nhom`, `ten_nhom`, `loai_nhom`, `tin_chi_yeu_cau` |

### 2.2. Quan hệ (Relations)
| Quan hệ Gốc (EN) | Quan hệ Việt hóa (VI) | Quan hệ Nghịch đảo (VI) | Số cạnh (Subgraph GNN) | Vai trò trong CompGCN |
| :--- | :--- | :--- | :---: | :--- |
| `TEACHES_SKILL` | `DAY_KY_NANG` | `NGUOC_DAY_KY_NANG` | 194 | **Quan hệ mục tiêu (Target)** |
| `TEACHES_KNOWLEDGE` | `DAY_KIEN_THUC` | `NGUOC_DAY_KIEN_THUC` | 157 | **Quan hệ mục tiêu (Target)** |
| `SUPPORTS_SKILL` | `BO_TRO_KY_NANG` | `NGUOC_BO_TRO_KY_NANG` | 28 | **Quan hệ mục tiêu (Target)** |
| `SUPPORTS_KNOWLEDGE` | `BO_TRO_KIEN_THUC` | `NGUOC_BO_TRO_KIEN_THUC` | 148 | **Quan hệ mục tiêu (Target)** |
| `HAS_CLO` | `CO_CHUAN_DAU_RA` | `NGUOC_CO_CHUAN_DAU_RA` | 185 | Cấu trúc đề cương |
| `HAS_OBJECTIVE` | `CO_MUC_TIEU` | `NGUOC_CO_MUC_TIEU` | 314 | Cấu trúc đề cương |
| `HAS_LESSON` | `CO_BAI_HOC` | `NGUOC_CO_BAI_HOC` | 735 | Cấu trúc đề cương |
| `HAS_CONCEPT` | `CO_KHAI_NIEM` | `NGUOC_CO_KHAI_NIEM` | 1.960 | Cầu nối khái niệm (`vai_tro`) |
| `EVIDENCE_FOR` | `MINH_CHUNG_CHO` | `NGUOC_MINH_CHUNG_CHO` | 6.428 | Cầu nối minh chứng (`do_tin_cay`, `nguon_quy_trinh`) |

---

## 3. Kết quả Thực nghiệm Đối chiếu: Full Tiếng Anh vs. Full Tiếng Việt

### 3.1. Bảng Đối chiếu Trực tiếp Mô hình Đề xuất `CompGCN` (5-Fold Mean ± Std)

| Quan hệ (EN / VI) | Độ đo | CompGCN (Full EN) | CompGCN (Full VI) | Chênh lệch (VI − EN) | Tỷ lệ thay đổi | Ngôn ngữ tốt hơn |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **`TEACHES_SKILL`**<br>`DAY_KY_NANG`<br>*(194 cạnh)* | **AUC-ROC**<br>**AUC-PR**<br>**MRR**<br>**Hits@1**<br>**Hits@3**<br>**Hits@10** | **0.9210 ± 0.0188**<br>**0.7001 ± 0.0750**<br>**0.3069 ± 0.0568**<br>**0.1921 ± 0.0697**<br>0.3116 ± 0.0821<br>0.5813 ± 0.1239 | 0.9156 ± 0.0206<br>0.6860 ± 0.0873<br>0.2909 ± 0.0560<br>0.1702 ± 0.0606<br>**0.3188 ± 0.0567**<br>**0.5923 ± 0.0797** | -0.0054<br>-0.0141<br>-0.0160<br>-0.0218<br>**+0.0072**<br>**+0.0111** | -0.59%<br>-2.01%<br>-5.21%<br>-11.37%<br>**+2.30%**<br>**+1.90%** | Tương đương (~92%)<br>EN nhỉnh nhẹ<br>EN nhỉnh nhẹ<br>EN<br>**VI (+ổn định hơn)**<br>**VI (+ổn định hơn)** |
| **`TEACHES_KNOWLEDGE`**<br>`DAY_KIEN_THUC`<br>*(157 cạnh)* | **AUC-ROC**<br>**AUC-PR**<br>**MRR**<br>**Hits@1**<br>**Hits@3**<br>**Hits@10** | **0.9217 ± 0.0296**<br>**0.7149 ± 0.1010**<br>**0.3331 ± 0.1121**<br>**0.2119 ± 0.1149**<br>**0.3662 ± 0.1264**<br>**0.6227 ± 0.1149** | 0.9096 ± 0.0315<br>0.6761 ± 0.0739<br>0.2832 ± 0.1066<br>0.1619 ± 0.1127<br>0.2940 ± 0.0971<br>0.5976 ± 0.1172 | -0.0120<br>-0.0387<br>-0.0499<br>-0.0500<br>-0.0722<br>-0.0250 | -1.31%<br>-5.42%<br>-14.98%<br>-23.57%<br>-19.72%<br>-4.02% | EN<br>EN<br>EN<br>EN<br>EN<br>EN |
| **`SUPPORTS_SKILL`**<br>`BO_TRO_KY_NANG`<br>*(28 cạnh - rất thưa)* | **AUC-ROC**<br>**AUC-PR**<br>**MRR**<br>**Hits@1**<br>**Hits@3**<br>**Hits@10** | **0.7604 ± 0.1857**<br>**0.4369 ± 0.2943**<br>**0.1855 ± 0.0703**<br>0.0536 ± 0.0659<br>**0.2079 ± 0.1449**<br>**0.5186 ± 0.3006** | 0.7544 ± 0.1842<br>0.3998 ± 0.2648<br>0.1736 ± 0.1402<br>**0.0857 ± 0.1143**<br>0.1679 ± 0.1674<br>0.3186 ± 0.2404 | -0.0060<br>-0.0371<br>-0.0119<br>**+0.0321**<br>-0.0400<br>-0.2000 | -0.79%<br>-8.49%<br>-6.40%<br>**+60.00%**<br>-19.24%<br>-38.57% | Tương đương<br>EN<br>EN nhỉnh nhẹ<br>**VI**<br>EN<br>EN |
| **`SUPPORTS_KNOWLEDGE`**<br>`BO_TRO_KIEN_THUC`<br>*(148 cạnh)* | **AUC-ROC**<br>**AUC-PR**<br>**MRR**<br>**Hits@1**<br>**Hits@3**<br>**Hits@10** | 0.7114 ± 0.0381<br>0.3947 ± 0.0607<br>0.1449 ± 0.0364<br>0.0589 ± 0.0342<br>**0.1590 ± 0.0498**<br>**0.3023 ± 0.0480** | **0.7254 ± 0.0242**<br>**0.4009 ± 0.0664**<br>**0.1480 ± 0.0506**<br>**0.0732 ± 0.0448**<br>0.1540 ± 0.0358<br>0.2975 ± 0.1045 | **+0.0140**<br>**+0.0062**<br>**+0.0031**<br>**+0.0143**<br>-0.0049<br>-0.0048 | **+1.96%**<br>**+1.57%**<br>**+2.15%**<br>**+24.19%**<br>-3.11%<br>-1.60% | **VI (+ổn định hơn)**<br>**VI**<br>**VI**<br>**VI**<br>Tương đương<br>Tương đương |
| **TRUNG BÌNH VĨ MÔ**<br>(`MACRO_AVG` 4 quan hệ) | **AUC-ROC**<br>**AUC-PR**<br>**MRR**<br>**Hits@1**<br>**Hits@3**<br>**Hits@10** | **0.8286 ± 0.0551**<br>**0.5617 ± 0.1027**<br>**0.2426 ± 0.0325**<br>**0.1291 ± 0.0160**<br>**0.2612 ± 0.0647**<br>**0.5062 ± 0.0761** | 0.8262 ± 0.0547<br>0.5407 ± 0.0898<br>0.2239 ± 0.0453<br>0.1228 ± 0.0391<br>0.2337 ± 0.0554<br>0.4515 ± 0.0705 | -0.0024<br>-0.0209<br>-0.0187<br>-0.0064<br>-0.0275<br>-0.0547 | -0.29%<br>-3.73%<br>-7.69%<br>-4.92%<br>-10.53%<br>-10.81% | Tương đương (-0.29%)<br>EN nhỉnh nhẹ<br>EN nhỉnh nhẹ<br>Tương đương<br>EN<br>EN |

---

### 3.2. Toàn cảnh 4 Kiến trúc (SBERT Zero-Shot, HeteroSAGE, R-GCN, CompGCN) trên Trung bình Vĩ mô 4 Quan hệ

| Mô hình | Ngôn ngữ | Macro AUC-ROC | Macro AUC-PR | Macro MRR | Macro Hits@1 | Macro Hits@3 | Macro Hits@10 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **SBERT (Zero-Shot)** | Full EN | 0.8094 ± 0.0332 | 0.5663 ± 0.0628 | 0.1709 ± 0.0139 | 0.0954 ± 0.0098 | 0.1807 ± 0.0367 | 0.3002 ± 0.0314 |
| **SBERT (Zero-Shot)** | Full VI | 0.8090 ± 0.0326 | 0.5641 ± 0.0646 | 0.1460 ± 0.0222 | 0.0740 ± 0.0168 | 0.1355 ± 0.0286 | 0.2909 ± 0.0339 |
| **HeteroSAGE** | Full EN | 0.5410 ± 0.0543 | 0.2087 ± 0.0289 | 0.0024 ± 0.0006 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| **HeteroSAGE** | Full VI | 0.5029 ± 0.0655 | 0.1877 ± 0.0391 | 0.0023 ± 0.0006 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| **R-GCN** | Full EN | 0.7063 ± 0.0661 | 0.3740 ± 0.0702 | 0.1124 ± 0.0352 | 0.0767 ± 0.0280 | 0.1138 ± 0.0426 | 0.1982 ± 0.0715 |
| **R-GCN** | Full VI | 0.7113 ± 0.0853 | 0.3876 ± 0.0968 | 0.1053 ± 0.0523 | 0.0566 ± 0.0460 | 0.1000 ± 0.0645 | 0.2119 ± 0.0811 |
| **CompGCN (Đề xuất)** | **Full EN** | **0.8286 ± 0.0551** | **0.5617 ± 0.1027** | **0.2426 ± 0.0325** | **0.1291 ± 0.0160** | **0.2612 ± 0.0647** | **0.5062 ± 0.0761** |
| **CompGCN (Đề xuất)** | **Full VI** | **0.8262 ± 0.0547** | **0.5407 ± 0.0898** | **0.2239 ± 0.0453** | **0.1228 ± 0.0391** | **0.2337 ± 0.0554** | **0.4515 ± 0.0705** |

### 3.3. Đối chiếu Trọng số Tàn dư Tự học $\sigma(\alpha_\tau)$ của CompGCN
| Thực thể (EN / VI) | $\sigma(\alpha)$ Bản Tiếng Anh | $\sigma(\alpha)$ Bản Tiếng Việt | Nhận xét |
| :--- | :---: | :---: | :--- |
| `HocPhan` / `HocPhan` | 0.5540 ± 0.0009 | 0.5527 ± 0.0012 | Hội tụ ổn định quanh tỷ lệ ~55% Văn bản / ~45% Đồ thị |
| `KyNangESCO` / `KyNangESCO` | 0.5477 ± 0.0002 | 0.5484 ± 0.0004 | Bất biến theo ngôn ngữ biểu diễn |
| `CLO` / `ChuanDauRa` | 0.5498 ± 0.0000 | 0.5498 ± 0.0000 | Đồng nhất tuyệt đối |
| `MucTieuHocPhan` / `MucTieuHocPhan` | 0.5498 ± 0.0000 | 0.5498 ± 0.0000 | Đồng nhất tuyệt đối |
| `Bai` / `BaiHoc` | 0.5498 ± 0.0000 | 0.5498 ± 0.0000 | Đồng nhất tuyệt đối |
| `ConceptTag` / `TheKhaiNiem` | 0.5498 ± 0.0000 | 0.5498 ± 0.0000 | Đồng nhất tuyệt đối |

---

## 4. Biện luận Khoa học: Tại sao Tiếng Anh và Tiếng Việt có Sự Phân hóa theo Loại Quan hệ?

1. **Tính bất biến bậc cao về năng lực phân lớp của CompGCN (`Macro AUC-ROC`: `0.8286` EN vs `0.8262` VI, chỉ lệch `0.29%`)**:
   - Thứ tự ưu việt giữa các kiến trúc (`CompGCN > SBERT Zero-Shot > R-GCN >> HeteroSAGE`) và điểm cân bằng trọng số tàn dư ($\sigma(\alpha) \approx 0.55$) được **bảo toàn tuyệt đối** trên cả hai ngôn ngữ. Điều này chứng minh kiến trúc CompGCN + RotatE học được quy luật cấu trúc đồ thị thực chất thay vì phụ thuộc vào đặc trưng từ vựng của riêng một ngôn ngữ.

2. **Vì sao bản Full Tiếng Việt đạt hiệu quả tương đương hoặc VƯỢT bản Tiếng Anh trên `DAY_KY_NANG` (`Hits@10: 59.23%` VI vs `58.13%` EN; `Hits@3: 31.88%` VI vs `31.16%` EN) và `BO_TRO_KIEN_THUC` (`AUC-ROC: 0.7254` VI vs `0.7114` EN, `Hits@1: +24.2%`)?**
   - Đề cương gốc của trường đại học Việt Nam (`ten_hoc_phan`, `mo_ta_tom_tat`, `ChuanDauRa`, `MucTieuHocPhan`, `BaiHoc`) được biên soạn **nguyên bản bằng tiếng Việt** theo văn phong sư phạm đại học Việt Nam (sử dụng hệ động từ Bloom tiếng Việt: *vận dụng, thiết kế, phân tích, xây dựng, triển khai...*).
   - Khi các thực thể kỹ năng hành động ESCO (`ky_nang_nang_luc`) được dịch chuẩn xác sang tiếng Việt, các mệnh đề hành động giữa đề cương gốc và ESCO khớp trực tiếp trong cùng một không gian đơn ngữ tiếng Việt, giúp giảm phương sai xếp hạng giữa các fold (độ lệch chuẩn `Hits@10` của `DAY_KY_NANG` giảm mạnh từ `±0.1239` ở bản Anh xuống chỉ còn `±0.0797` ở bản Việt).

3. **Vì sao bản Full Tiếng Anh lại vượt trội hơn ở độ đo xếp hạng chính xác (`MRR`, `Hits@1`, `Hits@3`) trên quan hệ `TEACHES_KNOWLEDGE` / `DAY_KIEN_THUC`?**
   - Bằng chứng rõ nét nhất nằm ở mô hình thuần ngữ nghĩa **`SBERT Zero-Shot`** trên `TEACHES_KNOWLEDGE`: khi chuyển từ Tiếng Anh sang Tiếng Việt, `MRR` của SBERT sụt giảm mạnh từ **`0.3291` xuống `0.2050` (-37.7%)** và `Hits@10` giảm từ **`0.5368` xuống `0.3341` (-37.8%)**.
   - **Nguyên nhân gốc rễ từ đặc thù thuật ngữ CNTT và mô hình nhúng đa ngữ (`paraphrase-multilingual-MiniLM-L12-v2`)**:
     - Các thực thể kiến thức (`knowledge`) của ESCO chủ yếu là **danh từ thuật ngữ chuyên ngành chuẩn hóa cao trong tiếng Anh** (ví dụ: *incremental development, network engineering, relational database, object-oriented modelling*). Trong tiếng Anh, mỗi thuật ngữ có tính định danh gần như duy nhất (canonical term).
     - Khi dịch sang tiếng Việt hoặc đối sánh với đề cương tiếng Việt, cùng một khái niệm CNTT thường tồn tại hiện tượng **phân tán đồng nghĩa (synonym dispersion)** (ví dụ: *phát triển tăng dần / phát triển lặp tăng trưởng*; *kỹ thuật mạng / công nghệ mạng máy tính*) và bị bộ tách từ đa ngữ SentencePiece phân mảnh thành nhiều subword nhỏ hơn, đồng thời dữ liệu tiền huấn luyện của `paraphrase-multilingual-MiniLM-L12-v2` giàu văn bản kỹ thuật tiếng Anh hơn tiếng Việt.
   - **Vai trò cứu cánh của cấu trúc đồ thị CompGCN trên Tiếng Việt**: Dù đặc trưng văn bản khởi tạo `SBERT (VI)` trên `DAY_KIEN_THUC` chỉ đạt `Hits@10 = 0.3341`, mô hình **`CompGCN (VI)` đã kéo `Hits@10` vọt lên `0.5976` (+78.9% so với SBERT-VI)** và `AUC-ROC` đạt `0.9096` (tiệm cận mức `0.9217` của Tiếng Anh) nhờ tổng hợp thông điệp đa bước qua cầu nối `HocPhan -> TheKhaiNiem -> MINH_CHUNG_CHO -> KyNangESCO`.

4. **Khuyến nghị Khoa học cho Hệ thống Thực tế**:
   - Nếu sử dụng bộ nhúng đa ngữ gọn nhẹ (`paraphrase-multilingual-MiniLM-L12-v2`), **biểu diễn tiếng Anh chuẩn hóa** giữ lợi thế nhẹ về độ chính xác xếp hạng Top-1/Top-3 trên các thực thể *thuật ngữ kiến thức (`Knowledge`)* (`Macro MRR 0.2426` vs `0.2239`).
   - Ngược lại, **luồng dữ liệu và schema Full Tiếng Việt** hoàn toàn khả thi cho triển khai hệ thống gợi ý và quản trị CTĐT nội địa tại Việt Nam: vừa đảm bảo tính trực quan 100% tiếng Việt cho giảng viên/sinh viên trên Neo4j, vừa đạt `AUC-ROC = 0.9156` và **`Hits@10 = 59.23%`** (vượt bản tiếng Anh `58.13%`) trên quan hệ cốt lõi nhất là **`DAY_KY_NANG` (`TEACHES_SKILL`)**. Để nâng thêm độ phân giải ngữ nghĩa cho `DAY_KIEN_THUC` ở bản Tiếng Việt, hướng phát triển tiếp theo có thể thay bộ nhúng đa ngữ MiniLM bằng mô hình nhúng chuyên biệt Tiếng Việt dung lượng lớn hơn (như `bkai-foundation-models/vietnamese-bi-encoder` hoặc `BAAI/bge-m3`).
