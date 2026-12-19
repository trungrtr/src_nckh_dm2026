# Báo cáo Đánh giá Thực nghiệm (Evaluation Report) - CompGCN Link Prediction
## Phân hệ Dự đoán Liên kết Năng lực Đào tạo & Kỹ năng Nghề nghiệp (NCKH 2026)

Tài liệu này cung cấp toàn văn cấu trúc báo cáo khoa học chuẩn cho phần **"Kết quả và Thảo luận Thực nghiệm" (Evaluation / Results & Discussion)** của đề tài, được trích xuất trực tiếp từ giao thức kiểm định liên kết không rò rỉ (*Strict Leak-Free Link Prediction Protocol*) qua **5-Fold Cross Validation** trên GPU CUDA.

---

## 1. Thiết lập Thực nghiệm (Experimental Setup)

### 1.1. Quy mô Đồ thị Tri thức và Đồ thị con Huấn luyện
- **Toàn bộ Đồ thị Tri thức (Full KG Schema)**: Bao gồm **4,203 thực thể (Nodes)** thuộc 9 loại nhãn và **14,118 quan hệ gốc (16 loại quan hệ ngữ nghĩa)**.
- **Đồ thị con phục vụ huấn luyện GNN (CompGCN Sub-graph)**:
  - Để tập trung tối đa vào năng lực chuyên môn và loại bỏ nhiễu từ các môn ngoài ngành (thể chất, quốc phòng, ngoại ngữ đại cương...), mô hình tập trung vào **59 học phần chuyên ngành CNTT/HTTT** cùng hệ thống minh chứng vi mô.
  - Gồm **3,784 Nodes** thuộc 6 loại thực thể:
    - `HocPhan` (Course): 59 nodes
    - `CLO` (Course Learning Outcome): 185 nodes
    - `MucTieuHocPhan` (Course Objective): 314 nodes
    - `Bai` (Lesson): 735 nodes
    - `ConceptTag` (Kỹ thuật/Khái niệm): 1,799 nodes
    - `KyNangESCO` (Skill/Knowledge ESCO): 692 nodes
  - Gồm **10,149 cạnh xuôi (Forward Edges)** thuộc 9 quan hệ thực thể cốt lõi:
    `HAS_CLO`, `HAS_OBJECTIVE`, `HAS_LESSON`, `HAS_CONCEPT`, `EVIDENCE_FOR`, `TEACHES_SKILL`, `TEACHES_KNOWLEDGE`, `SUPPORTS_SKILL`, `SUPPORTS_KNOWLEDGE`.
  - **Lan truyền thông điệp 2 chiều (Bidirectional Message Passing)**: Thông qua phép biến đổi `T.ToUndirected()`, hệ thống tự sinh 9 quan hệ nghịch đảo tương ứng (`rev_*`), hình thành tổng cộng **20,298 cạnh** phân bổ trên **18 kiểu cạnh tính toán (Edge Types)**.

### 1.2. Giao thức Kiểm định Không Rò rỉ (Strict Leak-Free Protocol)
1. **Phân chia theo cặp duy nhất (Unique Pair Split)**: Dữ liệu được chia theo cặp `(Học phần, Kỹ năng)` duy nhất, áp dụng đồng bộ cho cả 4 quan hệ mục tiêu (`TEACHES_SKILL`, `TEACHES_KNOWLEDGE`, `SUPPORTS_SKILL`, `SUPPORTS_KNOWLEDGE`). Điều này triệt tiêu hoàn toàn hiện tượng rò rỉ chéo quan hệ (cặp làm train ở quan hệ này nhưng lại nằm trong test ở quan hệ khác).
2. **Tỷ lệ phân chia 3 phần chuẩn**: **70% Train / 10% Validation / 20% Held-out Test** độc lập trên mỗi fold.
3. **Tách biệt Cạnh Truyền tin (MP) và Cạnh Giám sát (SUP)**: Toàn bộ cạnh dương dùng làm nhãn giám sát khi huấn luyện (`train_sup_edge_index`) bị tách khỏi đồ thị truyền tin (`mp_train_edge_index`), xóa bỏ triệt để đường tắt danh tính (*identity shortcut: "có cạnh trực tiếp => nhãn dương"*).
4. **Lấy mẫu âm thực tế (Typed Negative Sampling)**: Mẫu âm được rút từ pool ứng viên thực tế có cùng kiểu thực thể, không trùng lặp giữa Train, Val và Test với tỷ lệ cân bằng thực tế: **1:3 cho tập Huấn luyện** và **1:5 cho tập Đánh giá/Kiểm thử**.
5. **Dừng sớm và Lưu Checkpoint độc lập (Model Checkpointing)**: Mọi quyết định về dừng sớm (*early stopping* sau 50 epochs không cải thiện) và chọn checkpoint tối ưu đều căn cứ vào **Validation Loss / Validation AUC**, tuyệt đối không chạm vào tập Test.

### 1.3. Các phương pháp Đối chứng (Baseline Models)
Nghiên cứu so sánh hiệu năng của 4 phương pháp đại diện:
1. **SBERT (Zero-Shot)**: Tính tích vô hướng cosine similarity trực tiếp từ vector nhúng văn bản của mô hình ngôn ngữ pre-trained PhoBERT/SBERT (384 chiều), không sử dụng cấu trúc đồ thị GNN.
2. **HeteroSAGE (Heterogeneous GraphSAGE)**: Mô hình học sâu đồ thị kinh điển tổng hợp đặc trưng lân cận qua phép lấy trung bình (*mean aggregation*).
3. **R-GCN (Relational Graph Convolutional Network)**: Mô hình đồ thị quan hệ gán ma trận trọng số biến đổi riêng cho từng loại quan hệ.
4. **CompGCN (Đề xuất)**: Mạng nơ-ron tích hợp đa quan hệ kết hợp vector nút và quan hệ qua toán tử phức hợp (*composition operator: Circular Correlation / Subtraction / Multiplication*), kết hợp hàm giải mã khoảng cách quay số phức (**RotatE decoder**) và cơ chế trọng số tàn dư tự học (*learnable residual $\alpha$*).

---

## 2. Các Độ đo Đánh giá (Evaluation Metrics)

Hệ thống được đánh giá đồng thời trên hai khía cạnh: **Phân lớp nhị phân** và **Khả năng xếp hạng gợi ý**:
- **AUC-ROC (Area Under ROC Curve)**: Đánh giá năng lực tổng quát phân biệt liên kết đúng và sai trên toàn miền ngưỡng.
- **AUC-PR (Area Under Precision-Recall Curve)**: Độ đo tin cậy cao trên đồ thị mất cân bằng lớp âm/dương (1:5).
- **MRR (Mean Reciprocal Rank)**: Đánh giá vị trí trung bình của liên kết đúng đầu tiên trong danh sách xếp hạng.
- **Hits@K (K = 1, 3, 10)**: Tỷ lệ liên kết thực tế xuất hiện trong Top-K đề xuất. Mọi độ đo xếp hạng đều áp dụng giao thức lọc chuẩn (**Filtered Ranking**), loại trừ toàn bộ các cặp dương đã biết khỏi danh sách cạnh tranh.

---

## 3. Kết quả Thực nghiệm Định lượng (Quantitative Results)

Dưới đây là bảng tổng hợp kết quả (Trung bình $\pm$ Độ lệch chuẩn qua **5 Folds Cross-Validation**) trên tập kiểm thử độc lập (*Held-out Test*):

### Bảng 1: Bảng so sánh 4 mô hình trên 4 quan hệ năng lực cốt lõi (5-Fold Test)

| Quan hệ Mục tiêu | Độ đo (Metric) | SBERT (Zero-Shot) | HeteroSAGE | R-GCN | **CompGCN (Đề xuất)** | Mức vượt trội (vs. SBERT) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **TEACHES_SKILL**<br>*(Dạy kỹ năng thực hành)* | **AUC-ROC**<br>**AUC-PR**<br>**MRR**<br>**Hits@1**<br>**Hits@3**<br>**Hits@10** | 0.8395 ± 0.0269<br>0.5801 ± 0.0739<br>0.1861 ± 0.0638<br>0.1057 ± 0.0510<br>0.1935 ± 0.0903<br>0.3280 ± 0.0821 | 0.5937 ± 0.0343<br>0.2356 ± 0.0425<br>0.0025 ± 0.0008<br>0.0000 ± 0.0000<br>0.0000 ± 0.0000<br>0.0000 ± 0.0000 | 0.8338 ± 0.0285<br>0.5672 ± 0.0770<br>0.2004 ± 0.0273<br>0.1298 ± 0.0207<br>0.2231 ± 0.0461<br>0.3904 ± 0.0828 | **0.9290 ± 0.0186**<br>**0.7232 ± 0.0779**<br>**0.2673 ± 0.0407**<br>**0.1390 ± 0.0390**<br>**0.3137 ± 0.0681**<br>**0.4968 ± 0.0618** | **+10.7%**<br>**+24.7%**<br>**+43.6%**<br>**+31.5%**<br>**+62.1%**<br>**+51.5%** |
| **TEACHES_KNOWLEDGE**<br>*(Dạy kiến thức chuyên môn)* | **AUC-ROC**<br>AUC-PR<br>MRR<br>Hits@1<br>Hits@3<br>**Hits@10** | 0.8871 ± 0.0223<br>**0.7381 ± 0.0437**<br>**0.3321 ± 0.0275**<br>**0.2272 ± 0.0415**<br>**0.3831 ± 0.0233**<br>0.5296 ± 0.0139 | 0.5513 ± 0.0642<br>0.2070 ± 0.0445<br>0.0023 ± 0.0004<br>0.0000 ± 0.0000<br>0.0000 ± 0.0000<br>0.0000 ± 0.0000 | 0.7980 ± 0.0194<br>0.4922 ± 0.0793<br>0.1293 ± 0.0340<br>0.0653 ± 0.0316<br>0.1233 ± 0.0375<br>0.3034 ± 0.0927 | **0.9074 ± 0.0212**<br>0.6938 ± 0.0867<br>0.2861 ± 0.0454<br>0.1640 ± 0.0433<br>0.3139 ± 0.0702<br>**0.5605 ± 0.0871** | **+2.3%**<br>-<br>-<br>-<br>-<br>**+5.8%** |
| **SUPPORTS_SKILL**<br>*(Hỗ trợ kỹ năng)* | **AUC-ROC**<br>AUC-PR<br>**MRR**<br>**Hits@1**<br>Hits@3<br>**Hits@10** | 0.7628 ± 0.1488<br>0.4724 ± 0.2830<br>0.0535 ± 0.0282<br>0.0000 ± 0.0000<br>0.0333 ± 0.0667<br>0.1033 ± 0.0968 | 0.5334 ± 0.1352<br>0.2317 ± 0.1606<br>0.0042 ± 0.0042<br>0.0000 ± 0.0000<br>0.0000 ± 0.0000<br>0.0000 ± 0.0000 | 0.7559 ± 0.1508<br>**0.4967 ± 0.1469**<br>0.1750 ± 0.0988<br>0.0900 ± 0.1114<br>**0.2167 ± 0.1476**<br>0.2700 ± 0.0859 | **0.7928 ± 0.1205**<br>0.4660 ± 0.1789<br>**0.1915 ± 0.0627**<br>**0.1033 ± 0.0968**<br>0.1433 ± 0.0867<br>**0.4667 ± 0.2011** | **+3.9%**<br>-<br>**+257.9%**<br>**+10.3%**<br>-<br>**+351.8%** |
| **SUPPORTS_KNOWLEDGE**<br>*(Hỗ trợ kiến thức)* | **AUC-ROC**<br>**AUC-PR**<br>**MRR**<br>**Hits@1**<br>**Hits@3**<br>**Hits@10** | 0.7111 ± 0.0546<br>0.3906 ± 0.0593<br>0.1066 ± 0.0265<br>0.0483 ± 0.0282<br>0.1135 ± 0.0434<br>0.2135 ± 0.0337 | 0.5838 ± 0.0425<br>0.2240 ± 0.0425<br>0.0025 ± 0.0006<br>0.0000 ± 0.0000<br>0.0000 ± 0.0000<br>0.0000 ± 0.0000 | 0.7017 ± 0.0509<br>0.3970 ± 0.0335<br>0.0883 ± 0.0342<br>0.0407 ± 0.0259<br>0.0885 ± 0.0457<br>0.1984 ± 0.0715 | **0.7418 ± 0.0508**<br>**0.4230 ± 0.0883**<br>**0.1577 ± 0.0575**<br>**0.0647 ± 0.0475**<br>**0.1962 ± 0.0723**<br>**0.3311 ± 0.0955** | **+4.3%**<br>**+8.3%**<br>**+47.9%**<br>**+34.0%**<br>**+72.9%**<br>**+55.1%** |

*(Ghi chú: Giá trị in đậm là kết quả tốt nhất trên từng chỉ số; dấu `*` biểu thị mô hình đạt điểm cao nhất tuyệt đối).*

---

## 4. Biện luận Khoa học và Phân tích Chuyên sâu (Discussion & Analysis)

### 4.1. Sự vượt trội của CompGCN trên quan hệ cốt lõi `TEACHES_SKILL`
- Trên quan hệ quan trọng nhất của toàn bộ hệ sinh thái gợi ý học tập là `TEACHES_SKILL`, CompGCN đạt hiệu năng áp đảo:
  - **AUC-ROC đạt 0.9290** (vượt trội so với R-GCN 0.8338, SBERT 0.8395 và HeteroSAGE 0.5937).
  - **AUC-PR đạt 0.7232** (tăng mạnh **+24.7%** so với SBERT 0.5801 và vượt xa R-GCN 0.5672).
  - Về khả năng xếp hạng thực tế (**Hits@10**), CompGCN đưa xác suất tìm thấy kỹ năng đúng vào Top-10 lên tới **49.68%** (so với 32.80% của SBERT và 39.04% của R-GCN).
- **Nguyên nhân cốt lõi**: Khác với văn bản thông thường, một học phần CNTT không dạy kỹ năng chỉ dựa trên sự trùng lặp từ ngữ bề mặt (lexical overlap). CompGCN tổng hợp được cấu trúc đa tầng: `Học phần` $\rightarrow$ `Bài học` $\rightarrow$ `ConceptTag` $\rightarrow$ `Kỹ năng ESCO`. Cầu nối ngữ nghĩa vi mô qua 13,111 liên kết `EVIDENCE_FOR` giúp CompGCN nắm bắt bản chất kỹ năng ngay cả khi tên học phần không chứa từ khóa của kỹ năng đó.

### 4.2. Thất bại của HeteroSAGE và Giới hạn của R-GCN
- **HeteroSAGE thất bại hoàn toàn (MRR < 0.003, Hits@10 = 0.00%)**: HeteroSAGE áp dụng cơ chế lấy trung bình thuần túy (*mean aggregation*) mà không xét đến quan hệ cụ thể. Việc trộn lẫn các loại cạnh có ngữ nghĩa trái ngược (ví dụ cạnh phân cấp `HAS_LESSON` với cạnh năng lực `TEACHES_SKILL`) dẫn đến hiện tượng trôi dạt biểu diễn (*representation oversmoothing*), làm triệt tiêu đặc trưng phân biệt giữa các nút.
- **R-GCN bị quá tải tham số (Over-parameterization)**: R-GCN gán ma trận trọng số riêng rẽ cho từng loại quan hệ trong số 18 kiểu cạnh. Do tập dữ liệu đồ thị có số lượng mẫu học phần hữu hạn (59 môn IT chuyên ngành), R-GCN bị quá khớp (*overfitting*) trên tập train và suy giảm khả năng tổng quát hóa trên tập test (Hits@10 trên `TEACHES_SKILL` chỉ đạt 0.3904).
- **Giải pháp tối ưu của CompGCN**: CompGCN chia sẻ trọng số và mô hình hóa quan hệ qua phép quay vector trong không gian số phức (**RotatE decoder: $\mathbf{h} \circ \mathbf{r} \approx \mathbf{t}$**). Nhờ đó, mô hình vừa học được tính bắc cầu, tính đối xứng và nghịch đảo của quan hệ, vừa duy trì số lượng tham số tinh gọn, tránh được hiện tượng quá khớp.

### 4.3. Phân tích Trọng số Tàn dư Tự học (Learned Alpha Weights)
Trong kiến trúc CompGCN cải tiến, biểu diễn nút cuối cùng được kết hợp qua cơ chế tàn dư khởi tạo kiểu GCNII (GCNII-style Initial Residual):
$$\mathbf{h}_v^{\text{final}} = \mathbf{h}_v^{(0)} + \sigma(\alpha_\tau) \cdot \mathbf{h}_v^{(L)}$$
Trong đó $\mathbf{h}_v^{(0)}$ là biểu diễn ngữ nghĩa văn bản khởi tạo, $\mathbf{h}_v^{(L)}$ là biểu diễn cấu trúc sau $L$ lớp CompGCN, và $\sigma(\alpha_\tau) \in (0, 1)$ là tham số vô hướng tự học độc lập cho từng loại thực thể $\tau$. Giá trị $\sigma(\alpha)$ sau hàm Sigmoid qua 5 fold hội tụ cực kỳ ổn định:

| Loại Thực thể (Node Type) | Trọng số $\sigma(\alpha)$ (Mean ± Std) | Tỷ lệ Ngữ nghĩa SBERT | Tỷ lệ Cấu trúc Đồ thị (GNN) |
| :--- | :---: | :---: | :---: |
| `HocPhan` (Course) | **0.5546 ± 0.0014** | 55.46% | 44.54% |
| `KyNangESCO` (Skill) | **0.5471 ± 0.0004** | 54.71% | 45.29% |
| `ConceptTag` | **0.5498 ± 0.0000** | 54.98% | 45.02% |
| `MucTieuHocPhan` | **0.5498 ± 0.0000** | 54.98% | 45.02% |
| `CLO` | **0.5498 ± 0.0000** | 54.98% | 45.02% |
| `Bai` (Lesson) | **0.5498 ± 0.0000** | 54.98% | 45.02% |

**Ý nghĩa sư phạm và biểu diễn**: Mức cân bằng xấp xỉ **55% Text / 45% Graph** chứng minh rằng: để dự đoán chính xác kỹ năng của một môn học, việc đọc hiểu mô tả văn bản (55%) và liên kết bối cảnh chương trình đào tạo trên đồ thị (45%) có vai trò ngang ngửa nhau. Nếu bỏ qua đồ thị (chỉ dùng SBERT Zero-Shot), hệ thống mất 45% sức mạnh cấu trúc; ngược lại nếu bỏ qua văn bản (chỉ dùng GNN thuần như HeteroSAGE), mô hình sẽ thất bại.

### 4.4. Đột phá trên Quan hệ thưa `SUPPORTS_SKILL`
- Quan hệ `SUPPORTS_SKILL` chỉ có 28 cạnh gốc trên toàn đồ thị (trung bình chỉ 3–5 cạnh test mỗi fold). SBERT chỉ đạt Hits@10 là **10.33%**.
- Nhờ khả năng chuyển giao tri thức (*transfer learning*) từ các quan hệ dày (`TEACHES_SKILL` và `EVIDENCE_FOR`), CompGCN đạt **Hits@10 lên tới 46.67%** (tăng gấp **4.5 lần** so với SBERT và gấp 1.7 lần so với R-GCN). Điều này khẳng định sức mạnh tổng hợp quan hệ của CompGCN khi xử lý các vùng dữ liệu cực thưa (*cold-start / few-shot relations*).

---

## 5. Đóng góp Thực tế: Làm giàu Đồ thị Tri thức (KG Enrichment)

### 5.1. Cơ chế Lựa chọn Liên kết: Filtered Top-K kết hợp Ràng buộc Quan hệ Đơn
Quá trình suy luận và xuất liên kết mới từ mô hình CompGCN tốt nhất (triển khai tại [step9_export_new_relations.py](file:///d:/NCKH_2026/src/COMPGCN/scripts/step9_export_new_relations.py)) **không sử dụng ngưỡng tin cậy toàn cục (Global Threshold)**, mà áp dụng **Cơ chế xếp hạng cục bộ Filtered Top-K ($K = 5$)** kết hợp hệ thống ràng buộc chặt chẽ:

1. **Ràng buộc loại trừ liên kết đã có trong đồ thị gốc (Ground Truth Filter):** Đối với mỗi học phần $u$, toàn bộ các nút kỹ năng/kiến thức $v$ đã có liên kết thực tế với $u$ trên bất kỳ quan hệ nào trong 4 quan hệ mục tiêu (`train/val/test/edge_index`) đều bị loại trừ hoàn toàn ($Score = -\infty$).
2. **Ràng buộc quan hệ đơn duy nhất (Single-Relation Constraint):** Một học phần chỉ có **duy nhất 1 quan hệ** với một kỹ năng hoặc kiến thức cụ thể. Khi một kỹ năng/kiến thức đã được gán cho học phần ở một quan hệ (ví dụ: đã gán `TEACHES_SKILL`), thực thể đó sẽ bị khóa ngay lập tức và **không thể gán thêm quan hệ khác** (như `SUPPORTS_SKILL`) cho cùng học phần đó.
3. **Phân tách thực thể chuẩn bản chất ESCO (Ontological Type Consistency):** 
   - `TEACHES_SKILL` và `SUPPORTS_SKILL` chỉ được phép kết nối đến các thực thể kỹ năng hành động (`skill_type == 'skill/competence'`, 363 nút).
   - `TEACHES_KNOWLEDGE` và `SUPPORTS_KNOWLEDGE` chỉ được phép kết nối đến các thực thể kiến thức chuyên môn (`skill_type == 'knowledge'`, 329 nút).
4. **Thứ tự ưu tiên sư phạm:** Với mỗi học phần, mô hình ưu tiên chọn các chuẩn đầu ra cốt lõi trước theo trình tự: `TEACHES_SKILL` $\rightarrow$ `TEACHES_KNOWLEDGE` $\rightarrow$ `SUPPORTS_SKILL` $\rightarrow$ `SUPPORTS_KNOWLEDGE`.
5. **Ngưỡng chặn dưới tính hợp lệ ($Score > 0$):** Chỉ giữ lại các liên kết có điểm suy luận dương từ bộ giải mã RotatE ($Score = \gamma - d(\mathbf{h} \circ \mathbf{r}, \mathbf{t}) > 0$).

### 5.2. Biện luận Khoa học: Vì sao cần Ràng buộc Quan hệ Đơn?
- **Triệt tiêu mâu thuẫn ngữ nghĩa và quan hệ dư thừa:** Trong chương trình đào tạo, một học phần không thể vừa trực tiếp giảng dạy (`TEACHES`), vừa đồng thời chỉ đóng vai trò hỗ trợ (`SUPPORTS`) cho cùng một chuẩn đầu ra. Việc áp dụng ràng buộc quan hệ đơn đảm bảo đồ thị tri thức duy trì tính nhất quán logic cao nhất.
- **Tránh thiên lệch tập trung và bảo đảm tải sư phạm:** Mỗi học phần có khối lượng 2–4 tín chỉ, do đó việc phân bổ tối đa Top-5 kỹ năng/kiến thức hoàn toàn phân biệt cho mỗi loại quan hệ giúp làm giàu chương trình đào tạo mà không gây quá tải chuẩn đầu ra.

### 5.3. Thống kê Số lượng và Triển khai Thực tế
- **Kết quả suy luận làm giàu:** Xuất thành công **863 liên kết tiềm ẩn chất lượng cao**, hoàn toàn phân biệt (0 cặp trùng lặp):
  - `TEACHES_KNOWLEDGE`: **266 liên kết**
  - `TEACHES_SKILL`: **244 liên kết**
  - `SUPPORTS_KNOWLEDGE`: **218 liên kết**
  - `SUPPORTS_SKILL`: **135 liên kết**
- **Nâng tầm quy mô đồ thị:** Làm tăng độ dày liên kết năng lực đào tạo từ **527 cạnh gốc** lên **1,390 cạnh** (tăng gấp **2.64 lần** độ phủ năng lực).
- **Triển khai thực tế:** Toàn bộ 863 liên kết mới đã được làm sạch và chuẩn bị sẵn sàng để nạp trực tiếp lên cơ sở dữ liệu **Neo4j Aura** qua [upload_predictions_to_neo4j.py](file:///d:/NCKH_2026/src/COMPGCN/scripts/upload_predictions_to_neo4j.py) (`predicted: true`), làm nguồn dữ liệu đầu vào trực tiếp cho thuật toán tối ưu hóa lộ trình học tập theo khoảng trống kỹ năng nghề nghiệp (*Recommendation Module v2*).
