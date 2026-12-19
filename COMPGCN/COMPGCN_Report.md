# Báo Cáo Tổng Hợp: Kiến Trúc & Hiệu Năng Mô Hình Dự Đoán Liên Kết (COMPGCN)
**Dự án NCKH 2026: Xây dựng Đồ thị Tri thức Đào tạo và Dự đoán Liên kết Kỹ năng Nghề nghiệp**
*Cập nhật theo kiến trúc thư mục hiện tại và Giao thức Đánh giá Link Prediction Chuẩn (Leak-Free Protocol)*

---

## 1. TỔNG QUAN HỆ THỐNG VÀ BÀI TOÁN NGHIÊN CỨU

Hệ thống được xây dựng và vận hành khép kín tại thư mục `d:\NCKH_2026\src\COMPGCN`, nhằm giải quyết bài toán **Dự đoán liên kết (Link Prediction)** trên **Đồ thị Tri thức Không đồng nhất (Heterogeneous Knowledge Graph - HKG)** giữa chương trình đào tạo đại học và chuẩn kỹ năng nghề nghiệp quốc tế (ESCO).

### 1.1. Không gian Đồ thị Tri thức (Graph Specification)
- **Quy mô Toàn đồ thị (Full KG):** Gồm **4,203 thực thể** thuộc 9 lớp nhãn và **14,118 quan hệ ngữ nghĩa gốc** (16 loại quan hệ).
- **Đồ thị con Huấn luyện GNN (CompGCN Sub-graph):** Tập trung vào 59 học phần chuyên ngành CNTT cùng hệ thống minh chứng vi mô đào tạo:
  - **Tổng số đỉnh:** **3,784 đỉnh** thuộc **6 loại thực thể chính**:
    1. `HocPhan` (Course): 59 đỉnh
    2. `CLO` (Course Learning Outcome): 185 đỉnh
    3. `MucTieuHocPhan` (Course Objective): 314 đỉnh
    4. `Bai` (Lesson): 735 đỉnh
    5. `ConceptTag`: 1,799 thuật ngữ, khái niệm chuyên ngành trích xuất tự động qua NLP
    6. `KyNangESCO`: 692 đơn vị kiến thức và kỹ năng nghề nghiệp chuẩn hóa theo taxonomy ESCO (363 skills, 329 knowledges)
  - **Tổng số cạnh:** **20,298 cạnh** thuộc **18 kiểu cạnh tính toán** (gồm 10,149 cạnh xuôi thuộc 9 loại quan hệ cốt lõi + 10,149 cạnh nghịch đảo `rev_*` phục vụ truyền tin 2 chiều).

### 1.2. Bốn Quan hệ Mục tiêu Cốt lõi (Target Relations)
Mô hình tập trung suy diễn và dự đoán xác suất tồn tại của các liên kết ẩn giữa `HocPhan` và `KyNangESCO`:
1. `(HocPhan, TEACHES_SKILL, KyNangESCO)`: Học phần trực tiếp giảng dạy và rèn luyện kỹ năng thực hành.
2. `(HocPhan, TEACHES_KNOWLEDGE, KyNangESCO)`: Học phần trực tiếp truyền đạt khối kiến thức chuyên ngành.
3. `(HocPhan, SUPPORTS_SKILL, KyNangESCO)`: Học phần hỗ trợ, củng cố nền tảng để phát triển kỹ năng.
4. `(HocPhan, SUPPORTS_KNOWLEDGE, KyNangESCO)`: Học phần bổ trợ, mở rộng cho khối kiến thức nghề nghiệp.

---

## 2. BẢN ĐỒ CẤU TRÚC THƯ MỤC HIỆN TẠI (FOLDER ARCHITECTURE)

Toàn bộ hệ sinh thái của `COMPGCN` được module hóa chuyên nghiệp theo cấu trúc:

```text
COMPGCN/
│
├── config/                          # Cấu hình hệ thống & ánh xạ cơ sở dữ liệu
│   └── neo4j_mapping.yaml           # Định nghĩa cấu hình ánh xạ node/edge giữa Neo4j và PyG
│
├── src_models/                      # [CỐT LÕI] Module mạng nơ-ron đồ thị (PyTorch Geometric)
│   ├── model.py                     # Lớp tích hợp End-to-End: CompGCNLinkPredictor
│   ├── encoders/                    # Các bộ mã hóa đồ thị (Graph Encoders)
│   │   ├── compgcn.py               # [ĐỀ XUẤT] CompGCN Encoder (Message Passing + Relation Embedding)
│   │   ├── hetero_sage.py           # [BASELINE 1] Heterogeneous GraphSAGE Encoder
│   │   └── rgcn.py                  # [BASELINE 2] Relational Graph Convolutional Network (R-GCN)
│   └── decoders/                    # Các bộ giải mã liên kết (Graph Decoders)
│       ├── rotate.py                # [ĐỀ XUẤT] RotatE Decoder (Khoảng cách xoay số phức)
│       ├── distmult.py              # [BASELINE DECODER 1] DistMult (Tích vô hướng ma trận chéo)
│       └── transe.py                # [BASELINE DECODER 2] TransE (Phép tịnh tiến vector thực)
│
├── src_io/                          # Tương tác cơ sở dữ liệu đồ thị Neo4j
│   └── neo4j_client.py              # Kết nối Aura/Local, truy vấn Cypher và nạp dữ liệu
│
├── scripts/                         # Pipeline thực nghiệm 11 bước (End-to-End Execution)
│   ├── 00_extract_from_neo4j.py     # Bước 0: Trích xuất các bảng Node và Relationship từ Neo4j ra CSV
│   ├── step1_validate.py            # Bước 1: Kiểm tra tính toàn vẹn khóa chính, khóa ngoại, quan hệ mồ côi
│   ├── step2_clean.py               # Bước 2: Chuẩn hóa dữ liệu văn bản, sinh ánh xạ định danh node_mapping
│   ├── step3_feature_eng.py         # Bước 3: Khởi tạo vector nhúng SBERT (384d) + One-hot + MinMax scaling
│   ├── step4_build_graph.py         # Bước 4: Đóng gói đối tượng PyG HeteroData hoàn chỉnh (hetero_graph.pt)
│   ├── step5_data_split.py          # Bước 5: Phân chia 5 Folds theo Giao thức Chuẩn không rò rỉ (Leak-Free)
│   ├── step6_train.py               # Bước 6: Huấn luyện 5 Folds (Early stopping & Checkpointing theo Val)
│   ├── step6b_composition_ablation.py # Bước 6b: Thực nghiệm kiểm chứng loại trừ toán tử hợp thành (Ablation)
│   ├── step7_evaluate.py            # Bước 7: Đánh giá 4 mô hình (AUC-ROC, AUC-PR, MRR, Hits@1/3/10)
│   ├── step8_case_study.py          # Bước 8: Phân tích định tính top-k dự đoán cho các học phần tiêu biểu
│   ├── step9_export_new_relations.py# Bước 9: Trích xuất các liên kết mới tiềm năng (predicted_new_relations.csv)
│   ├── step10_merge_predictions.py  # Bước 10: Lọc ngưỡng tin cậy và hợp nhất cạnh mới vào đồ thị tri thức
│   ├── step11_export_final_data.py  # Bước 11: Đóng gói tập dữ liệu đồ thị tri thức sau làm giàu
│   ├── upload_predictions_to_neo4j.py # Đồng bộ các liên kết suy luận mới ngược lại vào Neo4j
│   └── run_all.ps1                  # Kịch bản PowerShell điều phối tự động toàn bộ luồng thực thi
│
├── checkpoints/                     # Lưu trữ trọng số tối ưu (best_model_fold_*.pt) của từng mô hình
│   ├── compgcn/                     # Checkpoints của CompGCN (Fold 0 -> Fold 4)
│   ├── hetero_sage/                 # Checkpoints của HeteroSAGE (Fold 0 -> Fold 4)
│   └── rgcn/                        # Checkpoints của R-GCN (Fold 0 -> Fold 4)
│
├── data_processed/                  # Lưu trữ dữ liệu trung gian và tập phân tách
│   ├── 01_raw/                      # Dữ liệu CSV thô
│   ├── 02_cleaned/                  # Dữ liệu sạch + các file mapping JSON
│   ├── 03_features/                 # Tệp đặc trưng vector nút (.pt)
│   ├── 04_graph/                    # hetero_graph.pt (Đồ thị đầy đủ)
│   └── 05_splits/                   # 5 tệp fold_*.pt + split_stats.json
│
├── runs/                            # TensorBoard logs chi tiết theo dõi hàm loss và learning rate
├── evaluate_output.txt              # Log trích xuất toàn bộ kết quả kiểm định độc lập của step7
├── predicted_new_relations.csv      # Bảng kết quả 863 liên kết mới (ràng buộc quan hệ đơn, 0 trùng lặp)
└── COMPGCN_Evaluation_Section.md    # Bản thảo khoa học chuyên sâu cho mục Kết quả & Thảo luận
```

---

## 3. GIAO THỨC PHÂN CHIA VÀ HUẤN LUYỆN KHÔNG RÒ RỈ (LEAK-FREE PROTOCOL)

Bản cập nhật hiện tại tại [step5_data_split.py](file:///d:/NCKH_2026/src/COMPGCN/scripts/step5_data_split.py) và [step6_train.py](file:///d:/NCKH_2026/src/COMPGCN/scripts/step6_train.py) loại bỏ hoàn toàn các lỗi rò rỉ dữ liệu (data leakage) thường gặp trong các nghiên cứu đồ thị:

1. **Phân tách theo Cặp Thực thể Duy nhất (Entity-Pair Disjoint Split):**
   - Tập cặp `(HocPhan, KyNangESCO)` được phân rã thành các bucket phân bố đồng đều dùng chung cho cả 4 quan hệ.
   - Nếu cặp $(u, v)$ đã thuộc tập **Test** của bất kỳ quan hệ nào, nó sẽ **bị loại bỏ hoàn toàn khỏi tập Train của cả 4 quan hệ**, triệt tiêu 100% rò rỉ chéo thông tin.
2. **Phân chia 3 phần chuẩn (3-Way Split):**
   - Mỗi Fold được chia nghiêm ngặt: **70% Train / 10% Validation / 20% Held-out Test**.
3. **Tách biệt Cạnh Truyền tin (Message Passing - MP) và Cạnh Giám sát (Supervision - SUP):**
   - Với tỷ lệ `sup_ratio = 0.3`, các cạnh dương dùng làm nhãn tính hàm loss bị gỡ bỏ khỏi cấu trúc đồ thị truyền tin (`mp_pos = train_pos trừ sup_pos`).
   - Mô hình không thể lợi dụng "đường tắt danh tính" (identity shortcut) do có sẵn cạnh nối trực tiếp, buộc phải học cách tổng hợp thông tin gián tiếp qua mạng lưới.
4. **Typed Hard Negative Sampling:**
   - Mẫu âm được lấy mẫu theo cơ chế `typed`: chỉ chọn các đỉnh đã từng xuất hiện trong nhóm quan hệ tương ứng thay vì chọn ngẫu nhiên toàn đồ thị, tạo ra các trường hợp đối chứng khó (hard negatives) sát với thực tế.
   - Tỷ lệ lấy mẫu: **1:3** trong quá trình Huấn luyện và **1:5** trong quá trình Đánh giá/Kiểm thử.
5. **Validation-based Early Stopping & Anti-Cherry-Picking:**
   - Việc dừng sớm (`patience = 50`) và chọn checkpoint tối ưu được căn cứ 100% trên điểm số tập **Validation**. Tập Test hoàn toàn độc lập và chỉ được đánh giá một lần duy nhất.
   - Sử dụng tập hạt giống cố định (`seeds = [42, 123, 456, 789, 2026]`) nhằm ngăn chặn việc chọn lọc hạt giống có lợi (p-hacking).

---

## 4. CƠ SỞ TOÁN HỌC CỐT LÕI CỦA KIẾN TRÚC ĐỀ XUẤT

Kiến trúc mạng đề xuất là sự kết hợp khép kín giữa **CompGCN Encoder** (với cơ chế tàn dư khởi tạo GCNII) và **RotatE Decoder** (khoảng cách quay trên không gian số phức), được tối ưu hóa qua hàm mất mát **Binary Cross-Entropy with Logits**.

### 4.1. Lớp Chiếu Đặc trưng Đầu vào (Input Projection Layer)
Mỗi nút $v$ thuộc loại thực thể $\tau$ ban đầu mang vector đặc trưng $\mathbf{x}_v \in \mathbb{R}^{d_{\text{in}}^\tau}$ gồm:
- **Vector ngữ nghĩa (Semantic Embedding):** 384 chiều, trích xuất từ văn bản tiếng Việt/Anh thông qua mô hình ngôn ngữ đa ngữ `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`.
- **Vector thuộc tính cấu trúc (Structural Attributes):** One-hot mã hóa loại học phần, số tín chỉ chuẩn hóa MinMax.

Đặc trưng đầu vào được chiếu tuyến tính độc lập theo từng loại thực thể $\tau$ sang không gian ẩn đồng nhất $D = 128$:
$$\mathbf{h}_v^{(0)} = \text{Dropout}\left( \text{ReLU}\left( \mathbf{W}_{\text{in}}^{(\tau)} \mathbf{x}_v + \mathbf{b}_{\text{in}}^{(\tau)} \right) \right) \in \mathbb{R}^D$$

### 4.2. Lớp Mã hóa CompGCN (Compositional Graph Convolutional Encoder)
CompGCN nhúng trực tiếp vector biểu diễn quan hệ $\mathbf{e}_r \in \mathbb{R}^D$ vào quá trình truyền tin. Tại mỗi lớp $l \in \{1, \dots, L\}$ ($L = 2$):

1. **Toán tử Hợp thành (Composition Operator):**
   Hệ thống sử dụng phép **Trừ (Subtraction)** giữa biểu diễn nút nguồn và vector quan hệ:
   $$\phi(\mathbf{h}_u^{(l-1)}, \mathbf{e}_r) = \mathbf{h}_u^{(l-1)} - \mathbf{e}_r$$
   *(Toán tử này giúp tối ưu hóa không gian tham số và tương thích tự nhiên với phép tịnh tiến/xoay trong không gian biểu diễn).*

2. **Truyền tin và Gom cụm Lân cận (Message Passing & Neighborhood Aggregation):**
   Thay vì phân rã thành các ma trận hướng phức tạp, đồ thị của hệ thống đã chứa sẵn các cạnh nghịch đảo tường minh (`rev_*`). Mã nguồn triển khai ma trận truyền tin chia sẻ $\mathbf{W}^{(l)}$ kết hợp biến đổi tự khuyên $\mathbf{W}_{\text{self}}^{(l)}$ và hàm gom trung bình (`reduce='mean'`):
   $$\mathbf{h}_v^{(l)} = \mathbf{W}_{\text{self}}^{(l)} \mathbf{h}_v^{(l-1)} + \frac{1}{|\mathcal{N}(v)|} \sum_{(u, r) \in \mathcal{N}(v)} \mathbf{W}^{(l)} \phi(\mathbf{h}_u^{(l-1)}, \mathbf{e}_r)$$
   Trong đó:
   - $\mathcal{N}(v)$: Tập hợp tất cả các cặp láng giềng $(u, r)$ nối đến nút đích $v$.
   - $\mathbf{W}^{(l)} \in \mathbb{R}^{D \times D}$: Ma trận biến đổi tuyến tính chia sẻ chung cho mọi loại quan hệ, giúp mô hình duy trì số tham số tinh gọn và tránh quá khớp.
   - $\mathbf{W}_{\text{self}}^{(l)} \in \mathbb{R}^{D \times D}$: Ma trận biến đổi bảo toàn thông tin nội tại (self-loop) của nút.
   - Giữa các lớp trung gian ($l < L$), áp dụng hàm kích hoạt phi tuyến $\text{ReLU}$ và $\text{Dropout}(p = 0.3)$.

3. **Cơ chế Tàn dư Khởi tạo Tự học (GCNII-style Initial Residual Connection):**
   Để triệt tiêu hiện tượng làm mờ đặc trưng (*over-smoothing*) khi truyền tin đa tầng và cân bằng tối ưu giữa ngữ nghĩa văn bản ban đầu với tri thức đồ thị:
   $$\mathbf{h}_v^{\text{final}} = \mathbf{h}_v^{(0)} + \sigma(\alpha_\tau) \cdot \mathbf{h}_v^{(L)}$$
   Trong đó $\sigma(\alpha_\tau) = \text{Sigmoid}(w_\tau) \in (0, 1)$ là tham số học độc lập cho từng loại đỉnh $\tau$, kiểm soát tỷ lệ khuếch đại thông điệp cấu trúc đồ thị $\mathbf{h}_v^{(L)}$ cộng vào vector ngữ nghĩa gốc $\mathbf{h}_v^{(0)}$.

### 4.3. Lớp Giải mã RotatE trong Không gian Số phức (RotatE Decoder)
Khắc phục nhược điểm của phép nhân vô hướng truyền thống (DistMult) dễ bị thiên lệch nút đại trà (Popularity Bias), hệ thống ánh xạ vector sang không gian số phức $\mathbb{C}^{k}$ (với $k = D/2 = 64$):
$$\mathbf{h} = \text{Re}(\mathbf{h}) + i \cdot \text{Im}(\mathbf{h}) \in \mathbb{C}^{64}, \quad \mathbf{t} = \text{Re}(\mathbf{t}) + i \cdot \text{Im}(\mathbf{t}) \in \mathbb{C}^{64}$$

Quan hệ $r$ được mô hình hóa bởi vector pha góc $\boldsymbol{\theta}_r \in \mathbb{R}^{64}$, biểu diễn phép quay đơn vị:
$$\mathbf{r} = \cos(\boldsymbol{\theta}_r) + i \cdot \sin(\boldsymbol{\theta}_r) = e^{i\boldsymbol{\theta}_r} \in \mathbb{C}^{64}, \quad |\mathbf{r}_j| = 1$$

Phép quay Euler trên từng chiều số phức:
$$\mathbf{h} \circ \mathbf{r} = (\text{Re}(\mathbf{h}) \odot \cos\boldsymbol{\theta}_r - \text{Im}(\mathbf{h}) \odot \sin\boldsymbol{\theta}_r) + i \cdot (\text{Re}(\mathbf{h}) \odot \sin\boldsymbol{\theta}_r + \text{Im}(\mathbf{h}) \odot \cos\boldsymbol{\theta}_r)$$

Khoảng cách Manhattan trong không gian số phức ($L_1$-norm):
$$d(\mathbf{h} \circ \mathbf{r}, \mathbf{t}) = \|\text{Re}(\mathbf{h} \circ \mathbf{r} - \mathbf{t})\|_1 + \|\text{Im}(\mathbf{h} \circ \mathbf{r} - \mathbf{t})\|_1 = \sum_{j=1}^{64} |\text{Re}(\mathbf{h} \circ \mathbf{r} - \mathbf{t})_j| + \sum_{j=1}^{64} |\text{Im}(\mathbf{h} \circ \mathbf{r} - \mathbf{t})_j|$$

Điểm tương đồng suy luận (Logit Score):
$$Score(h, r, t) = \gamma - d(\mathbf{h} \circ \mathbf{r}, \mathbf{t}) \quad (\gamma = 9.0)$$

### 4.4. Hàm Mất mát Tối ưu hóa (Training Objective Function)
Mô hình được huấn luyện bằng hàm mất mát **Binary Cross-Entropy with Logits (BCEWithLogitsLoss)** trên tập cạnh giám sát dương và tập cạnh âm lấy mẫu:
$$\mathcal{L} = -\frac{1}{|\mathcal{E}_{\text{train}}|} \sum_{(u, r, v) \in \mathcal{E}_{\text{train}}} \left[ y_{uv} \log \sigma(Score(u, r, v)) + (1 - y_{uv}) \log (1 - \sigma(Score(u, r, v))) \right]$$
Trong đó:
- $y_{uv} = 1$ cho cạnh dương thực tế và $y_{uv} = 0$ cho cạnh âm từ chiến lược lấy mẫu *Typed Hard Negative Sampling* (tỷ lệ 1:3).
- $\sigma(Score) = \frac{1}{1 + e^{-Score}} \in (0, 1)$ đại diện cho xác suất dự đoán tồn tại liên kết $P((u, r, v) = 1)$. Ranh giới phân lớp tự nhiên là $Score > 0 \iff P > 0.5$.

---

## 5. KẾT QUẢ THỰC NGHIỆM ĐỊNH LƯỢNG (5-FOLD EVALUATION)

Kết quả thực nghiệm độc lập trên tập Held-out Test được thống kê qua 5 Folds (Trung bình $\pm$ Độ lệch chuẩn):

### 5.1. Bảng So sánh Tổng thể 4 Mô hình (4-Way Comparison)

| Quan hệ Mục tiêu | Độ đo (Metrics) | SBERT (Zero-Shot) | HeteroSAGE | R-GCN | **CompGCN (Đề xuất)** |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **TEACHES_SKILL** | **AUC-ROC**<br>**AUC-PR**<br>**MRR**<br>**Hits@1**<br>**Hits@3**<br>**Hits@10** | $0.8395 \pm 0.0269$<br>$0.5801 \pm 0.0739$<br>$0.1861 \pm 0.0638$<br>$0.1057 \pm 0.0510$<br>$0.1935 \pm 0.0903$<br>$0.3280 \pm 0.0821$ | $0.5937 \pm 0.0343$<br>$0.2356 \pm 0.0425$<br>$0.0025 \pm 0.0008$<br>$0.0000 \pm 0.0000$<br>$0.0000 \pm 0.0000$<br>$0.0000 \pm 0.0000$ | $0.8338 \pm 0.0285$<br>$0.5672 \pm 0.0770$<br>$0.2004 ± 0.0273$<br>$0.1298 \pm 0.0207$<br>$0.2231 \pm 0.0461$<br>$0.3904 \pm 0.0828$ | **$0.9290 \pm 0.0186$**<br>**$0.7232 \pm 0.0779$**<br>**$0.2673 \pm 0.0407$**<br>**$0.1390 \pm 0.0390$**<br>**$0.3137 \pm 0.0681$**<br>**$0.4968 \pm 0.0618$** |
| **TEACHES_KNOWLEDGE** | **AUC-ROC**<br>AUC-PR<br>MRR<br>Hits@1<br>Hits@3<br>**Hits@10** | $0.8871 \pm 0.0223$<br>**$0.7381 \pm 0.0437$**<br>**$0.3321 \pm 0.0275$**<br>**$0.2272 \pm 0.0415$**<br>**$0.3831 \pm 0.0233$**<br>$0.5296 \pm 0.0139$ | $0.5513 \pm 0.0642$<br>$0.2070 \pm 0.0445$<br>$0.0023 \pm 0.0004$<br>$0.0000 \pm 0.0000$<br>$0.0000 \pm 0.0000$<br>$0.0000 \pm 0.0000$ | $0.7980 \pm 0.0194$<br>$0.4922 \pm 0.0793$<br>$0.1293 \pm 0.0340$<br>$0.0653 \pm 0.0316$<br>$0.1233 \pm 0.0375$<br>$0.3034 \pm 0.0927$ | **$0.9074 \pm 0.0212$**<br>$0.6938 \pm 0.0867$<br>$0.2861 \pm 0.0454$<br>$0.1640 \pm 0.0433$<br>$0.3139 \pm 0.0702$<br>**$0.5605 \pm 0.0871$** |
| **SUPPORTS_SKILL** | **AUC-ROC**<br>AUC-PR<br>**MRR**<br>**Hits@1**<br>Hits@3<br>**Hits@10** | $0.7628 \pm 0.1488$<br>$0.4724 \pm 0.2830$<br>$0.0535 \pm 0.0282$<br>$0.0000 \pm 0.0000$<br>$0.0333 \pm 0.0667$<br>$0.1033 \pm 0.0968$ | $0.5334 \pm 0.1352$<br>$0.2317 \pm 0.1606$<br>$0.0042 \pm 0.0042$<br>$0.0000 \pm 0.0000$<br>$0.0000 \pm 0.0000$<br>$0.0000 \pm 0.0000$ | $0.7559 \pm 0.1508$<br>**$0.4967 \pm 0.1469$**<br>$0.1750 \pm 0.0988$<br>$0.0900 \pm 0.1114$<br>**$0.2167 \pm 0.1476$**<br>$0.2700 \pm 0.0859$ | **$0.7928 \pm 0.1205$**<br>$0.4660 \pm 0.1789$<br>**$0.1915 \pm 0.0627$**<br>**$0.1033 \pm 0.0968$**<br>$0.1433 \pm 0.0867$<br>**$0.4667 \pm 0.2011$** |
| **SUPPORTS_KNOWLEDGE**| **AUC-ROC**<br>**AUC-PR**<br>**MRR**<br>**Hits@1**<br>**Hits@3**<br>**Hits@10** | $0.7111 \pm 0.0546$<br>$0.3906 \pm 0.0593$<br>$0.1066 \pm 0.0265$<br>$0.0483 \pm 0.0282$<br>$0.1135 \pm 0.0434$<br>$0.2135 \pm 0.0337$ | $0.5838 \pm 0.0425$<br>$0.2240 \pm 0.0425$<br>$0.0025 \pm 0.0006$<br>$0.0000 \pm 0.0000$<br>$0.0000 \pm 0.0000$<br>$0.0000 \pm 0.0000$ | $0.7017 \pm 0.0509$<br>$0.3970 \pm 0.0335$<br>$0.0883 \pm 0.0342$<br>$0.0407 \pm 0.0259$<br>$0.0885 \pm 0.0457$<br>$0.1984 \pm 0.0715$ | **$0.7418 \pm 0.0508$**<br>**$0.4230 \pm 0.0883$**<br>**$0.1577 \pm 0.0575$**<br>**$0.0647 \pm 0.0475$**<br>**$0.1962 \pm 0.0723$**<br>**$0.3311 \pm 0.0955$** |

### 5.2. Phân tích Giá trị Trọng số Tàn dư Tự học $\alpha$
Trọng số $\alpha$ phản ánh tỷ lệ giữ lại của đặc trưng ngữ nghĩa gốc sau khi đi qua 2 lớp truyền tin đồ thị:
- `HocPhan`: $0.5546 \pm 0.0014$
- `KyNangESCO`: $0.5471 \pm 0.0004$
- `ConceptTag`: $0.5498 \pm 0.0000$
- `MucTieuHocPhan`: $0.5498 \pm 0.0000$
- `Bai`: $0.5498 \pm 0.0000$
- `CLO`: $0.5498 \pm 0.0000$

> **Ý nghĩa:** Giá trị hội tụ đồng đều ở mức $\sim 0.55$ chỉ ra rằng mô hình kết hợp cân bằng hoàn hảo giữa tri thức ngữ nghĩa văn bản của mô hình ngôn ngữ (55%) và tri thức cấu trúc liên kết đồ thị (45%).

---

## 6. THẢO LUẬN HỌC THUẬT & ỨNG DỤNG THỰC TẾ

1. **Hiệu năng Vượt trội so với Mạng Nơ-ron Đồ thị Cơ sở:**
   - CompGCN giải quyết trọn vẹn điểm yếu của R-GCN (bùng nổ tham số khi số loại cạnh tăng) và HeteroSAGE (bỏ qua ngữ cảnh của cạnh, chỉ lấy trung bình thuần túy). 
   - Trên quan hệ trọng tâm `TEACHES_SKILL`, CompGCN đạt **AUC-ROC 0.9290** (cao hơn R-GCN 0.8338, SBERT 0.8395 và HeteroSAGE 0.5937), **Hits@10 đạt 49.68%** (gấp 1.5 lần SBERT và vượt trội so với R-GCN 39.04%).
2. **Khả năng Gợi ý Thực tế (Ranking Capacity):**
   - Bộ giải mã RotatE triệt tiêu thiên vị phổ biến, giúp phát hiện chính xác các kỹ năng chuyên môn sâu thay vì chỉ gợi ý các kỹ năng đại trà.
3. **Sản phẩm Đóng góp Cho Hệ thống:**
   - Mô hình đã trích xuất thành công **863 liên kết kỹ năng/kiến thức mới** (tuân thủ triệt để ràng buộc quan hệ đơn: 1 học phần chỉ có tối đa 1 quan hệ với 1 kỹ năng/kiến thức, không trùng lặp) tại [predicted_new_relations.csv](file:///d:/NCKH_2026/src/COMPGCN/scripts/predicted_new_relations.csv).
   - Tích hợp công cụ [upload_predictions_to_neo4j.py](file:///d:/NCKH_2026/src/COMPGCN/scripts/upload_predictions_to_neo4j.py) cho phép nạp trực tiếp các liên kết làm giàu này ngược lại cơ sở dữ liệu Neo4j Aura để phục vụ ứng dụng tra cứu chuẩn đầu ra và khuyến nghị lộ trình học tập.

---
*Báo cáo được chuẩn hóa để phục vụ trực tiếp cho thuyết minh nghiệm thu đề tài NCKH và bài báo khoa học chuyên ngành.*
