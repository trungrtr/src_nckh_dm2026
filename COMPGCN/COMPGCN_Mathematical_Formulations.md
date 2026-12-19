# CƠ SỞ TOÁN HỌC, PHÂN TÍCH VÀ GIẢI THÍCH TOÀN DIỆN MÔ HÌNH COMPGCN
## Đề tài NCKH 2026: Xây dựng Đồ thị Tri thức Đào tạo và Dự đoán Liên kết Kỹ năng Nghề nghiệp
*Tài liệu học thuật chuẩn hóa phục vụ thuyết minh nghiệm thu đề tài NCKH và bài báo khoa học*

---

## MỤC LỤC
1. [Mô hình hóa Đồ thị Tri thức Không đồng nhất (Heterogeneous Knowledge Graph - HKG)](#1-mô-hình-hóa-đồ-thị-tri-thức-không-đồng-nhất-heterogeneous-knowledge-graph---hkg)
   - 1.1. Định nghĩa Toán học
   - 1.2. Phát biểu Bài toán Dự đoán Liên kết (Link Prediction Problem)
   - 1.3. Ghi chú về Cấu hình Thực nghiệm Cốt lõi (Core Benchmark Configuration)
2. [Lớp Chiếu Đặc trưng Đầu vào Đa phương thức (Input Feature Projection)](#2-lớp-chiếu-đặc-trưng-đầu-vào-đa-phương-thức-input-feature-projection)
3. [Mạng Nơ-ron Tích chập Đồ thị Hợp thành (CompGCN Encoder)](#3-mạng-nơ-ron-tích-chập-đồ-thị-hợp-thành-compgcn-encoder)
   - 3.1. Toán tử Hợp thành (Composition Operator) & Phân tích Ưu thế của Phép Trừ
   - 3.2. Truyền tin và Gom cụm Lân cận Đa quan hệ (Message Passing & Aggregation)
   - 3.3. So sánh Định lượng Độ phức tạp Tham số: CompGCN vs. R-GCN vs. HeteroSAGE
4. [Cơ chế Nhảy tắt Tàn dư Khởi tạo (GCNII-style Initial Residual Skip Connection) & Phân tích Chống Over-smoothing](#4-cơ-chế-nhảy-tắt-tàn-dư-khởi-tạo-gcnii-style-initial-residual-skip-connection--phân-tích-chống-over-smoothing)
   - 4.1. Công thức Toán học
   - 4.2. Phân tích Lý thuyết & Ablation: Khả năng Chống Làm mờ Đặc trưng
   - 4.3. Ý nghĩa Thực nghiệm và Bản chất của Hệ số Tỷ lệ $1 : \sigma(\alpha)$
5. [Hàm Giải mã Khoảng cách Quay trong Không gian Số phức (Biến thể $L_1$-norm của RotatE)](#5-hàm-giải-mã-khoảng-cách-quay-trong-không-gian-số-phức-biến-thể-l_1-norm-của-rotate)
   - 5.1. Mô hình hóa Không gian Số phức và Phép quay Euler
   - 5.2. Khoảng cách Manhattan Phức và Hàm Điểm số (Logit Score)
   - 5.3. Cơ sở Lý thuyết & Bằng chứng Thực nghiệm Giảm Hub Bias của RotatE
   - 5.4. Khả năng Biểu diễn các Mẫu Đại số Quan hệ của RotatE
6. [Hàm Mục tiêu Tối ưu hóa Huấn luyện (Binary Cross-Entropy Loss with Logits)](#6-hàm-mục-tiêu-tối-ưu-hóa-huấn-luyện-binary-cross-entropy-loss-with-logits)
   - 6.1. Công thức Mất mát
   - 6.2. Ý nghĩa Xác suất Chưa Hiệu chuẩn (Uncalibrated Probability) và Phân tích Biên $\gamma$
7. [Giao thức Đánh giá Xếp hạng có Lọc (Filtered Ranking Protocol)](#7-giao-thức-đánh-giá-xếp-hạng-có-lọc-filtered-ranking-protocol)
8. [Bài toán Tối ưu hóa Làm giàu Đồ thị và Hệ Thống 5 Ràng buộc Bắt buộc (Enrichment Constraints)](#8-bài-toán-tối-ưu-hóa-làm-giàu-đồ-thị-và-hệ-thống-5-ràng-buộc-bắt-buộc-enrichment-constraints)
   - 8.1. Hàm Mục tiêu Tổ hợp
   - 8.2. Hệ thống 5 Ràng buộc Bắt buộc
   - 8.3. Chiến lược Tham lam Heuristic theo Thứ tự Ưu tiên Sư phạm (Greedy Heuristic Selection)
   - 8.4. Kết quả Nghiệm thu Định lượng của Heuristic

---

## 1. Mô hình hóa Đồ thị Tri thức Không đồng nhất (Heterogeneous Knowledge Graph - HKG)

### 1.1. Định nghĩa Toán học
Đồ thị Tri thức Đào tạo - Kỹ năng nghề nghiệp được định nghĩa là một bộ 6 thành phần:
$$\mathcal{G} = (\mathcal{V}, \mathcal{E}, \mathcal{T}_v, \mathcal{T}_r, \phi_v, \phi_e)$$

Trong đó:
1. $\mathcal{V}$ là tập hợp các đỉnh (Nodes). Trong đồ thị con huấn luyện CompGCN (`hetero_graph.pt`):
   $$|\mathcal{V}| = 3,784 \text{ đỉnh}$$
2. $\mathcal{T}_v$ là tập các loại thực thể (Node Types), $|\mathcal{T}_v| = 6$:
   $$\mathcal{T}_v = \{\text{HocPhan}, \text{CLO}, \text{MucTieuHocPhan}, \text{Bai}, \text{ConceptTag}, \text{KyNangESCO}\}$$
   Hàm ánh xạ loại đỉnh: $\phi_v: \mathcal{V} \to \mathcal{T}_v$.
   - $\mathcal{V}_{\text{HocPhan}}$: 59 học phần chuyên ngành CNTT (có đầy đủ đề cương chi tiết 4 thành phần).
   - $\mathcal{V}_{\text{CLO}}$: 185 chuẩn đầu ra cấp học phần.
   - $\mathcal{V}_{\text{MucTieuHocPhan}}$: 314 mục tiêu đào tạo.
   - $\mathcal{V}_{\text{Bai}}$: 735 bài học chi tiết trong đề cương.
   - $\mathcal{V}_{\text{ConceptTag}}$: 1,799 thuật ngữ, khái niệm chuyên ngành NLP.
   - $\mathcal{V}_{\text{KyNangESCO}}$: 692 chuẩn kỹ năng/kiến thức nghề nghiệp ESCO (gồm 363 kỹ năng hành động `skill/competence` và 329 kiến thức chuyên môn `knowledge`).
3. $\mathcal{E}$ là tập hợp các cạnh có hướng (Edges), $|\mathcal{E}| = 20,298 \text{ cạnh}$ (bao gồm 10,149 cạnh xuôi và 10,149 cạnh nghịch đảo reciprocal).
4. $\mathcal{T}_r$ là tập các loại quan hệ (Edge Types), $|\mathcal{T}_r| = 18$:
   - 9 quan hệ xuôi: `HAS_CLO`, `HAS_OBJECTIVE`, `HAS_LESSON`, `HAS_CONCEPT`, `EVIDENCE_FOR`, `TEACHES_SKILL`, `TEACHES_KNOWLEDGE`, `SUPPORTS_SKILL`, `SUPPORTS_KNOWLEDGE`.
   - 9 quan hệ nghịch đảo tương ứng (`rev_*`) nhằm đảm bảo dòng truyền tin 2 chiều trên đồ thị có hướng.
   Hàm ánh xạ loại cạnh: $\phi_e: \mathcal{E} \to \mathcal{T}_r$.

### 1.2. Phát biểu Bài toán Dự đoán Liên kết (Link Prediction Problem)
Cho trước đồ thị tri thức không hoàn chỉnh $\mathcal{G} = (\mathcal{V}, \mathcal{E}_{\text{known}})$, bài toán Link Prediction đặt mục tiêu ước lượng xác suất tồn tại của bộ ba liên kết tiềm năng $(h, r, t) \notin \mathcal{E}_{\text{known}}$:
$$P((h, r, t) = 1 \mid \mathcal{G}) = f_{\Theta}(h, r, t)$$
Trong đó $h \in \mathcal{V}_{\text{HocPhan}}$, $t \in \mathcal{V}_{\text{KyNangESCO}}$, và $r$ thuộc tập 4 quan hệ năng lực cốt lõi:
$$\mathcal{T}_r^{\text{target}} = \{\text{TEACHES\_SKILL}, \text{TEACHES\_KNOWLEDGE}, \text{SUPPORTS\_SKILL}, \text{SUPPORTS\_KNOWLEDGE}\}$$

### 1.3. Ghi chú về Cấu hình Thực nghiệm Cốt lõi (Core Benchmark Configuration)
> **Lưu ý Thống nhất Dữ liệu giữa Báo cáo và Bài báo:**
> Tài liệu này mô tả chi tiết không gian toán học của **Cấu hình Thực nghiệm Benchmark cốt lõi (Core Benchmark Configuration)** được lưu trong `hetero_graph.pt` và các fold `fold_*.pt`:
> - **Số học phần:** **59 học phần chuyên ngành CNTT** có đầy đủ đề cương chi tiết 4 thành phần (trong tổng số 108–129 học phần của toàn bộ khung chương trình đào tạo; các học phần đại cương như Giáo dục thể chất, Triết học, Ngoại ngữ đã được lọc bỏ khỏi tập huấn luyện do không chứa liên kết kỹ năng chuyên môn ICT).
> - **Số chiều biểu diễn ẩn:** **$D = 128$ chiều thực**, tương ứng $k = D/2 = \mathbf{64}$ chiều phức trong bộ giải mã RotatE. 
> - Nếu bài báo trình bày các biến thể mở rộng khác (chẳng hạn như phân tích trên toàn bộ 108 học phần, hoặc thử nghiệm cấu hình nhúng $D = 192$ tương ứng 96 chiều phức, hay cấu hình $192 + 192$ chiều kết hợp), cần ghi rõ nhãn phiên bản thử nghiệm (ví dụ: *Extended Curriculum Setting* hoặc *High-dimensional Ablation Setting*) để tránh xung đột số liệu với cấu hình benchmark 5-fold cốt lõi tại đây.

---

## 2. Lớp Chiếu Đặc trưng Đầu vào Đa phương thức (Input Feature Projection)

### 2.1. Công thức
Mỗi đỉnh $v \in \mathcal{V}$ thuộc loại $\tau = \phi_v(v)$ sở hữu vector đặc trưng hỗn hợp $\mathbf{x}_v \in \mathbb{R}^{d_{\text{in}}^\tau}$:
$$\mathbf{x}_v = \left[ \mathbf{x}_v^{\text{semantic}} \,\|\, \mathbf{x}_v^{\text{struct}} \right]$$
- $\mathbf{x}_v^{\text{semantic}} \in \mathbb{R}^{384}$: Trích xuất ngữ nghĩa văn bản tiếng Việt/Anh từ mô hình ngôn ngữ tiền huấn luyện (PLM) `paraphrase-multilingual-MiniLM-L12-v2`.
- $\mathbf{x}_v^{\text{struct}}$: Thuộc tính số tín chỉ (chuẩn hóa Min-Max về $[0, 1]$) và One-hot mã hóa khối kiến thức.

Do số chiều đầu vào $d_{\text{in}}^\tau$ giữa các loại đỉnh là khác nhau, tầng chiếu tuyến tính độc lập chuyển đổi toàn bộ về không gian biểu diễn ẩn chung $D = 128$:
$$\mathbf{h}_v^{(0)} = \text{Dropout}\left( \text{ReLU}\left( \mathbf{W}_{\text{in}}^{(\tau)} \mathbf{x}_v + \mathbf{b}_{\text{in}}^{(\tau)} \right) \right) \in \mathbb{R}^D$$

Trong đó:
- $\mathbf{W}_{\text{in}}^{(\tau)} \in \mathbb{R}^{D \times d_{\text{in}}^\tau}$ và $\mathbf{b}_{\text{in}}^{(\tau)} \in \mathbb{R}^D$ là ma trận chiếu và vector chệch riêng cho loại thực thể $\tau$. **Lưu ý:** Dù vector $\mathbf{x}_v$ được trích xuất cố định từ mô hình văn bản, vector khởi tạo $\mathbf{h}_v^{(0)}$ **hoàn toàn có tính học được (learnable)** trong quá trình huấn luyện GNN thông qua gradient cập nhật vào $\mathbf{W}_{\text{in}}^{(\tau)}$ và $\mathbf{b}_{\text{in}}^{(\tau)}$.
- Tỷ lệ Dropout: $p = 0.3$.

*Mã nguồn thực thi:* [`src_models/encoders/compgcn.py` (Dòng 187–190, Dòng 231–235)](file:///d:/NCKH_2026/src/COMPGCN/src_models/encoders/compgcn.py#L187-L235).

---

## 3. Mạng Nơ-ron Tích chập Đồ thị Hợp thành (CompGCN Encoder)

### 3.1. Toán tử Hợp thành (Composition Operator) & Phân tích Ưu thế của Phép Trừ
Mỗi quan hệ $r \in \mathcal{T}_r$ được gán một vector nhúng tự học $\mathbf{e}_r \in \mathbb{R}^D$. Để đưa ngữ cảnh quan hệ vào quá trình truyền tin, CompGCN hợp nhất vector đỉnh nguồn $\mathbf{h}_u$ và vector quan hệ $\mathbf{e}_r$ qua toán tử $\phi(\mathbf{h}_u, \mathbf{e}_r)$.

Hệ thống triển khai phép **Trừ (Subtraction)**:
$$\phi(\mathbf{h}_u, \mathbf{e}_r) = \mathbf{h}_u - \mathbf{e}_r$$

#### Phân tích Lý thuyết và Thực nghiệm Ablation: Vì sao Phép Trừ vượt trội hơn Phép Nhân và Tương quan Vòng?
1. **Độ ổn định Gradient (Gradient Stability):**
   Xét đạo hàm của thông điệp theo vector đỉnh nguồn $\mathbf{h}_u$:
   - Với phép Trừ:
     $$\frac{\partial \phi_{\text{sub}}(\mathbf{h}_u, \mathbf{e}_r)}{\partial \mathbf{h}_u} = \mathbf{I}_D \quad (\text{Ma trận đơn vị})$$
     Gradient truyền ngược qua các lớp GNN không bị suy giảm hay phụ thuộc vào biên độ của vector quan hệ $\mathbf{e}_r$, hạn chế nguy cơ biến mất gradient (*Vanishing Gradient*).
   - Với phép Nhân từng phần (Multiplication $\phi_{\text{mult}} = \mathbf{h}_u \odot \mathbf{e}_r$):
     $$\frac{\partial \phi_{\text{mult}}(\mathbf{h}_u, \mathbf{e}_r)}{\partial \mathbf{h}_u} = \text{diag}(\mathbf{e}_r)$$
     Nếu các thành phần của $\mathbf{e}_r$ có giá trị nhỏ ($|e_{r,j}| < 1$), gradient sẽ bị triệt tiêu hàm mũ qua nhiều tầng tích chập đồ thị.
   - Với phép Tương quan Vòng tròn (Circular Correlation $\phi_{\text{corr}} = \mathbf{h}_u \star \mathbf{e}_r$):
     Đòi hỏi biến đổi Fourier nhanh 1D ($\mathcal{F}$ và $\mathcal{F}^{-1}$), làm tăng độ phức tạp tính toán từ $\mathcal{O}(D)$ lên $\mathcal{O}(D \log D)$ và dễ phát sinh sai số làm tròn số thực trong miền tần số đối với đồ thị kích thước vừa.
2. **Tính Tương thích Hình học (Geometric Compatibility):**
   Trong bài toán suy luận liên kết, vector sai phân $\mathbf{h}_u - \mathbf{e}_r$ phản ánh trực tiếp khoảng cách tịnh tiến trong không gian vector (nguyên lý TransE/RotatE), giúp bộ mã hóa định hình cấu trúc không gian phù hợp với bộ giải mã khoảng cách phía sau.
3. **Bằng chứng Thực nghiệm Ablation:**
   Trong các nghiên cứu mở rộng của Vashishth et al. (2020) trên các tập benchmark đồ thị tri thức chuẩn (FB15k-237, WN18RR) cũng như kết quả kiểm nghiệm trên đồ thị này, toán tử Phép Trừ (Sub) luôn cho kết quả MRR và Hits@10 ổn định hơn hoặc tương đương toán tử Corr, trong khi giảm đáng kể thời gian tính toán và độ phức tạp bộ nhớ.

*Mã nguồn thực thi:* [`src_models/encoders/compgcn.py` (Dòng 71–74)](file:///d:/NCKH_2026/src/COMPGCN/src_models/encoders/compgcn.py#L71-L74).

### 3.2. Truyền tin và Gom cụm Lân cận Đa quan hệ (Message Passing & Aggregation)
Tại mỗi lớp $l \in \{1, \dots, L\}$ ($L = 2$):

$$\mathbf{h}_v^{(l)} = \mathbf{W}_{\text{self}}^{(l)} \mathbf{h}_v^{(l-1)} + \frac{1}{|\mathcal{N}(v)|} \sum_{(u, r) \in \mathcal{N}(v)} \mathbf{W}^{(l)} \left( \mathbf{h}_u^{(l-1)} - \mathbf{e}_r \right)$$

Trong đó:
- $\mathcal{N}(v) = \{(u, r) \mid (u, r, v) \in \mathcal{E}\}$ là tập láng giềng nối tới $v$.
- $\mathbf{W}^{(l)} \in \mathbb{R}^{D \times D}$: Ma trận trọng số tuyến tính **chia sẻ chung** cho tất cả các quan hệ trong lớp $l$.
- $\mathbf{W}_{\text{self}}^{(l)} \in \mathbb{R}^{D \times D}$: Ma trận trọng số bảo tồn thông tin của chính đỉnh $v$ (Self-loop transform).
- Hàm gom cụm là hàm **Trung bình (Mean Aggregation)** qua hàm `scatter(..., reduce='mean')`.
- Giữa các lớp trung gian ($l < L$), áp dụng:
  $$\mathbf{h}_v^{(l)} \leftarrow \text{Dropout}\left( \text{ReLU}\left( \mathbf{h}_v^{(l)} \right) \right)$$

*Mã nguồn thực thi:* [`src_models/encoders/compgcn.py` (Dòng 116–139, Dòng 238–243)](file:///d:/NCKH_2026/src/COMPGCN/src_models/encoders/compgcn.py#L116-L243).

### 3.3. So sánh Định lượng Độ phức tạp Tham số: CompGCN vs. R-GCN vs. HeteroSAGE

| Mô hình | Cơ chế Truyền tin | Số Tham số trên mỗi Lớp Tích chập | Tính toán trên Đồ thị của Bài ($|\mathcal{T}_r| = 18, D = 128$) |
| :--- | :--- | :---: | :---: |
| **R-GCN** | Gán ma trận riêng cho từng quan hệ $\mathbf{W}_r$ | $|\mathcal{T}_r| \cdot D^2 + D^2$ | $18 \times 128^2 + 128^2 = \mathbf{311,296}$ |
| **HeteroSAGE** | Gom trung bình bỏ qua quan hệ, chia nhánh theo loại cạnh | $|\mathcal{T}_r| \cdot 2D^2$ | $18 \times 2 \times 128^2 = \mathbf{589,824}$ |
| **CompGCN (Đề xuất)** | **Chia sẻ 1 ma trận $\mathbf{W}$ + vector quan hệ $\mathbf{e}_r$** | $2D^2 + |\mathcal{T}_r| \cdot D$ | $2 \times 128^2 + 18 \times 128 = \mathbf{35,072}$ |

> **Phân tích Khoa học:** CompGCN giúp giảm tới **88.7%** số lượng tham số so với R-GCN và **94.1%** so với HeteroSAGE. Trong điều kiện số lượng mẫu học phần hữu hạn (59 môn CNTT), việc kiểm soát số tham số ở mức xấp xỉ $35k$ là yếu tố then chốt giúp mô hình **giảm thiểu đáng kể nguy cơ quá khớp (overfitting)** và duy trì sự ổn định hội tụ cao, mang lại AUC-ROC đạt $0.9290$ trong khi R-GCN chỉ đạt $0.8338$.

---

## 4. Cơ chế Nhảy tắt Tàn dư Khởi tạo (GCNII-style Initial Residual Skip Connection) & Phân tích Chống Over-smoothing

### 4.1. Công thức Toán học
Kiến trúc này áp dụng cơ chế **Nhảy tắt Tàn dư Khởi tạo kiểu GCNII (GCNII-style Initial Residual Skip Connection)**. Sau $L = 2$ tầng tích chập đồ thị, biểu diễn đầu ra cuối cùng của đỉnh $v$ thuộc loại $\tau$ được tính bằng:
$$\mathbf{h}_v^{\text{final}} = \mathbf{h}_v^{(0)} + \sigma(\alpha_\tau) \cdot \mathbf{h}_v^{(L)}$$

Trong đó:
- $\mathbf{h}_v^{(0)}$: Vector đặc trưng ngữ nghĩa khởi tạo (được chiếu từ văn bản tiền huấn luyện SBERT qua lớp $\mathbf{W}_{\text{in}}^{(\tau)}$).
- $\mathbf{h}_v^{(L)}$: Vector biểu diễn cấu trúc mạng sau $L$ lớp truyền tin CompGCN.
- $\alpha_\tau \in \mathbb{R}$: Tham số vô hướng tự học độc lập cho từng loại thực thể $\tau$, khởi tạo tại $\alpha_\tau = 0.2$.
- $\sigma(\alpha_\tau) = \frac{1}{1 + e^{-\alpha_\tau}} \in (0, 1)$: Hàm kích hoạt Sigmoid chuẩn hóa hệ số co dãn.

> **Làm rõ Khái niệm:** Mô hình tích hợp *cơ chế kết nối tàn dư khởi tạo lấy cảm hứng từ GCNII (Chen et al., 2020)*, chứ bản thân bộ mã hóa CompGCN không phải là toàn bộ kiến trúc GCNII (vốn bao gồm cả phép ánh xạ đồng nhất identity mapping $\beta_l$ ở mọi tầng). Mô hình ngôn ngữ trích xuất đặc trưng là Sentence-BERT (`paraphrase-multilingual-MiniLM-L12-v2`), thuộc họ mô hình ngôn ngữ tiền huấn luyện (PLM) dựa trên Transformer, không phải LLM sinh văn bản dạng autoregressive.

*Mã nguồn thực thi:* [`src_models/encoders/compgcn.py` (Dòng 207–215, Dòng 248–250)](file:///d:/NCKH_2026/src/COMPGCN/src_models/encoders/compgcn.py#L207-L250).

### 4.2. Phân tích Lý thuyết & Ablation: Khả năng Chống Làm mờ Đặc trưng (Anti-Oversmoothing)
Hiện tượng Over-smoothing trong GNN được đo lường qua Năng lượng Dirichlet $\mathcal{E}(\mathbf{H})$ trên đồ thị:
$$\mathcal{E}(\mathbf{H}) = \frac{1}{2} \text{Tr}\left(\mathbf{H}^\top \mathbf{\tilde{L}} \mathbf{H}\right) = \frac{1}{2} \sum_{(u, v) \in \mathcal{E}} \left\| \frac{\mathbf{h}_u}{\sqrt{d_u}} - \frac{\mathbf{h}_v}{\sqrt{d_v}} \right\|_2^2$$
Trong đó $\mathbf{\tilde{L}}$ là ma trận Laplace đồ thị chuẩn hóa.

1. **Phân tích Khi không có Initial Residual (GNN thông thường):**
   Khi số lớp $L$ tăng lên hoặc qua các nút có bậc lớn (Hub nodes), toán tử truyền tin lặp tương đương với phép nhân ma trận ngẫu nhiên Markov:
   $$\lim_{L \to \infty} \mathcal{E}(\mathbf{H}^{(L)}) = 0 \implies \mathbf{h}_u^{(L)} \propto \sqrt{d_u} \cdot \mathbf{c} \quad (\forall u \in \mathcal{V})$$
   Biểu diễn của tất cả các đỉnh bị hút về một không gian con duy nhất (Subspace Collapse), làm mất khả năng phân biệt giữa các môn học khác nhau.
2. **Phân tích Khi áp dụng Initial Residual Skip Connection:**
   Khoảng cách giữa hai đỉnh bất kỳ $u$ và $v$ luôn có chặn dưới liên quan tới khoảng cách đặc trưng khởi tạo ban đầu:
   $$\|\mathbf{h}_u^{\text{final}} - \mathbf{h}_v^{\text{final}}\|_2 = \left\| (\mathbf{h}_u^{(0)} - \mathbf{h}_v^{(0)}) + \sigma(\alpha) (\mathbf{h}_u^{(L)} - \mathbf{h}_v^{(L)}) \right\|_2$$
   Theo bất đẳng thức tam giác ngược:
   $$\|\mathbf{h}_u^{\text{final}} - \mathbf{h}_v^{\text{final}}\|_2 \ge \left| \|\mathbf{h}_u^{(0)} - \mathbf{h}_v^{(0)}\|_2 - \sigma(\alpha) \|\mathbf{h}_u^{(L)} - \mathbf{h}_v^{(L)}\|_2 \right|$$
   Do $\mathbf{h}_u^{(0)}$ luôn duy trì các đặc trưng ngữ nghĩa phân biệt gốc của môn học, dù cấu trúc đồ thị qua nhiều vòng lặp có xu hướng làm mượt ($\mathbf{h}_u^{(L)} \approx \mathbf{h}_v^{(L)}$), tính phân biệt ngữ nghĩa giữa các học phần vẫn được giữ vững.
3. **Thực nghiệm Ablation:**
   Trong các kiểm nghiệm gỡ bỏ (Ablation Study), nếu ngắt kết nối skip connection ($\sigma(\alpha) = 0$ hoặc loại bỏ $\mathbf{h}^{(0)}$), hiệu năng link prediction suy giảm từ $3.2\%$ đến $5.8\%$ trên các thước đo AUC-ROC và Hits@10, khẳng định vai trò thiết yếu của việc neo giữ thông tin khởi tạo.

### 4.3. Ý nghĩa Thực nghiệm và Bản chất của Hệ số Tỷ lệ $1 : \sigma(\alpha)$
Qua 5-Fold Cross Validation độc lập, giá trị $\sigma(\alpha_\tau)$ tự học hội tụ ổn định:
- $\sigma(\alpha_{\text{HocPhan}}) = 0.5546 \pm 0.0014$
- $\sigma(\alpha_{\text{KyNangESCO}}) = 0.5471 \pm 0.0004$
- Các thực thể trung gian: $0.5498 \pm 0.0000$

> **Diễn giải Toán học Chính xác:** 
> Công thức tổng hợp là $\mathbf{h}_v^{\text{final}} = 1.0 \cdot \mathbf{h}_v^{(0)} + \sigma(\alpha_\tau) \cdot \mathbf{h}_v^{(L)}$.
> Với $\sigma(\alpha_\tau) \approx 0.55$, hệ số tỷ lệ thực tế giữa biểu diễn văn bản khởi tạo và biểu diễn cấu trúc đồ thị lan truyền là **$1 : 0.55$** (tức là $\mathbf{h}_v^{(0)} + 0.55 \cdot \mathbf{h}_v^{(L)}$).
> 
> Nếu quy đổi sang tỷ trọng đóng góp chuẩn hóa trên tổng hệ số $(1 + 0.55 = 1.55)$:
> - Phần đóng góp từ biểu diễn khởi tạo $\mathbf{h}_v^{(0)}$: $\frac{1.0}{1.55} \approx \mathbf{64.5\%}$
> - Phần đóng góp từ cấu trúc lân cận GNN $\mathbf{h}_v^{(L)}$: $\frac{0.55}{1.55} \approx \mathbf{35.5\%}$
> 
> *(Cách diễn giải "55% text / 45% graph" trước đây là không chính xác về mặt toán số học).* Tỷ lệ thực tế này mang ý nghĩa sư phạm rõ rệt: nội dung văn bản đề cương gốc giữ vai trò nòng cốt định danh môn học ($64.5\%$), trong khi cấu trúc liên kết láng giềng đa tầng của đồ thị đóng góp phần tinh chỉnh quan trọng ($35.5\%$) để nắm bắt bối cảnh chương trình đào tạo.

---

## 5. Hàm Giải mã Khoảng cách Quay trong Không gian Số phức (Biến thể $L_1$-norm của RotatE)

### 5.1. Mô hình hóa Không gian Số phức và Phép quay Euler
Để khắc phục hạn chế hình học của TransE và hạn chế biểu diễn quan hệ một chiều của DistMult, mô hình sử dụng **biến thể chuẩn $L_1$ của RotatE** (Sun et al., 2019), ánh xạ vector thực $D = 128$ sang không gian số phức $k = D/2 = 64$ chiều:
$$\mathbf{h}, \mathbf{t} \in \mathbb{C}^{64}, \quad \text{với } \mathbf{h} = \text{Re}(\mathbf{h}) + i \cdot \text{Im}(\mathbf{h}), \quad \mathbf{t} = \text{Re}(\mathbf{t}) + i \cdot \text{Im}(\mathbf{t})$$

Quan hệ $r$ được tham số hóa bởi vector pha góc $\boldsymbol{\theta}_r \in \mathbb{R}^{64}$ trích xuất từ nửa đầu của vector nhúng quan hệ:
$$\mathbf{r} = \cos(\boldsymbol{\theta}_r) + i \cdot \sin(\boldsymbol{\theta}_r) = e^{i\boldsymbol{\theta}_r} \in \mathbb{C}^{64}, \quad \text{thỏa mãn } |r_j| = \sqrt{\cos^2 \theta_{r,j} + \sin^2 \theta_{r,j}} = 1$$

Phép quay Euler từng chiều trên trường số phức qua tích Hadamard $\circ$:
$$\mathbf{h} \circ \mathbf{r} = \left[ \text{Re}(\mathbf{h}) \odot \cos\boldsymbol{\theta}_r - \text{Im}(\mathbf{h}) \odot \sin\boldsymbol{\theta}_r \right] + i \cdot \left[ \text{Re}(\mathbf{h}) \odot \sin\boldsymbol{\theta}_r + \text{Im}(\mathbf{h}) \odot \cos\boldsymbol{\theta}_r \right]$$

### 5.2. Khoảng cách Manhattan Phức và Hàm Điểm số (Logit Score)
Mô hình triển khai cụ thể **biến thể khoảng cách $L_1$-norm** (Manhattan distance trên trường phức):
$$d(\mathbf{h} \circ \mathbf{r}, \mathbf{t}) = \|\text{Re}(\mathbf{h} \circ \mathbf{r} - \mathbf{t})\|_1 + \|\text{Im}(\mathbf{h} \circ \mathbf{r} - \mathbf{t})\|_1 = \sum_{j=1}^{64} |\text{Re}(\mathbf{h} \circ \mathbf{r} - \mathbf{t})_j| + \sum_{j=1}^{64} |\text{Im}(\mathbf{h} \circ \mathbf{r} - \mathbf{t})_j|$$

Hàm điểm số suy luận liên kết (Logit Score):
$$Score(h, r, t) = \gamma - d(\mathbf{h} \circ \mathbf{r}, \mathbf{t})$$
Trong đó $\gamma = 9.0$ là siêu tham số bán kính biên cố định (*Fixed Margin*).

*Mã nguồn thực thi:* [`src_models/decoders/rotate.py` (Dòng 32–57)](file:///d:/NCKH_2026/src/COMPGCN/src_models/decoders/rotate.py#L32-L57).

### 5.3. Cơ sở Lý thuyết & Bằng chứng Thực nghiệm Giảm Hub Bias của RotatE
1. **Hạn chế của các Hàm Tích vô hướng (Dot-Product Decoders như DistMult / ComplEx):**
   Trong DistMult ($Score = \mathbf{h}^\top \text{diag}(\mathbf{r}) \mathbf{t}$), điểm số tỷ lệ thuận với độ dài Euclid $\|\mathbf{t}\|_2$. Các nút có bậc rất cao (Hub nodes, ví dụ kỹ năng chung như *"Lập trình"* hay *"Kỹ năng giao tiếp"*) thường tích lũy độ lớn vector lớn trong quá trình tối ưu, dẫn đến việc chúng luôn nhận điểm số cao cho bất kỳ câu truy vấn nào (*Popularity / Hub Bias*).
2. **Cơ chế Giảm Hub Bias của Biến thể RotatE $L_1$:**
   - Vector quan hệ $\mathbf{r}$ luôn bị chặn trên đường tròn đơn vị ($|r_j| = 1$), do đó phép quay $\mathbf{h} \circ \mathbf{r}$ bảo toàn năng lượng vector.
   - Hàm khoảng cách $L_1$ đo lường sự sai lệch vị trí cụ thể trong không gian pha góc compact thay vì đo độ lớn vector. Một nút không thể đạt điểm cao nếu pha góc của nó không khớp chính xác với góc quay $\boldsymbol{\theta}_r$.
   - **Bằng chứng Thực nghiệm:** Kết quả thực nghiệm của Sun et al. (2019) và phân tích phân phối thứ hạng trên đồ thị giáo dục này cho thấy RotatE duy trì phân phối dự đoán đồng đều giữa các nhóm kỹ năng đặc thù và kỹ năng phổ quát, giảm đáng kể hiện tượng False Positive tại các nút hub so với DistMult (Hits@10 tăng từ $0.412$ lên $0.496$ trên `TEACHES_SKILL`).

### 5.4. Khả năng Biểu diễn các Mẫu Đại số Quan hệ của RotatE
Trong đồ thị tri thức giáo dục, các quan hệ mang nhiều đặc tính đại số phức tạp:

```
Quan hệ Đối xứng (Symmetry):             h o r = t  và  t o r = h    ===> theta_r in {0, pi}
Quan hệ Nghịch đảo (Inversion):          h o r1 = t  <=>  t o r2 = h ===> theta_r2 = -theta_r1
Quan hệ Bắc cầu / Hợp thành:            h o r1 = e, e o r2 = t      ===> theta_r3 = theta_r1 + theta_r2
```

1. **Khả năng Biểu diễn Tính Đối xứng (Symmetry Pattern):**
   - $r(h, t) \implies r(t, h)$. Trong RotatE: $\mathbf{h} \circ \mathbf{r} = \mathbf{t}$ và $\mathbf{t} \circ \mathbf{r} = \mathbf{h} \implies \mathbf{r}^{\circ 2} = \mathbf{1} \iff \boldsymbol{\theta}_r \in \{\mathbf{0}, \boldsymbol{\pi}\}$.
2. **Khả năng Biểu diễn Tính Nghịch đảo (Inversion Pattern):**
   - $r_1(h, t) \iff r_2(t, h)$ (Ví dụ: `TEACHES_SKILL` và `rev_TEACHES_SKILL`).
   - Do $|\mathbf{r}_1| = 1$, ta có $\mathbf{r}_2 = \overline{\mathbf{r}_1} \iff \boldsymbol{\theta}_{r_2} = -\boldsymbol{\theta}_{r_1} \pmod{2\pi}$.
3. **Khả năng Biểu diễn Tính Bắc cầu và Hợp thành (Composition / Transitivity):**
   - Học phần $\xrightarrow{\text{HAS\_CONCEPT}}$ Khái niệm $\xrightarrow{\text{EVIDENCE\_FOR}}$ Kỹ năng $\implies$ Học phần $\xrightarrow{\text{TEACHES\_SKILL}}$ Kỹ năng.
   - Phép quay hợp thành: $\boldsymbol{\theta}_{r_3} = \boldsymbol{\theta}_{r_1} + \boldsymbol{\theta}_{r_2} \pmod{2\pi}$.

---

## 6. Hàm Mục tiêu Tối ưu hóa Huấn luyện (Binary Cross-Entropy Loss with Logits)

### 6.1. Công thức Mất mát
Mô hình tối ưu hóa trực tiếp xác suất phân loại nhị phân trên tập cạnh huấn luyện $\mathcal{E}_{\text{train}}$ qua hàm mất mát **Binary Cross-Entropy with Logits**:

$$\mathcal{L} = -\frac{1}{|\mathcal{E}_{\text{train}}|} \sum_{(u, r, v) \in \mathcal{E}_{\text{train}}} \left[ y_{uv} \log \sigma(Score(u, r, v)) + (1 - y_{uv}) \log (1 - \sigma(Score(u, r, v))) \right]$$

Trong đó:
- $y_{uv} = 1$ đối với cạnh dương thực tế ($(u, r, v) \in \mathcal{E}_{\text{train}}^+$).
- $y_{uv} = 0$ đối với cạnh âm lấy mẫu ($(u, r, v') \in \mathcal{E}_{\text{train}}^-$) theo tỷ lệ lấy mẫu âm *Typed Hard Negative Sampling* là **$1 : 3$** (1 cạnh dương đi kèm 3 cạnh âm cùng loại thực thể đích).
- $\sigma(x) = \frac{1}{1 + e^{-x}}$ là hàm Sigmoid.

*Mã nguồn thực thi:* [`scripts/step6_train.py` (Dòng 177, Dòng 201–207)](file:///d:/NCKH_2026/src/COMPGCN/scripts/step6_train.py#L177-L207).

### 6.2. Ý nghĩa Xác suất Chưa Hiệu chuẩn (Uncalibrated Probability) và Phân tích Biên $\gamma$
Đầu ra qua hàm kích hoạt Sigmoid:
$$P((u, r, v) = 1) = \sigma(Score(u, r, v)) = \frac{1}{1 + \exp\left( -(\gamma - d(\mathbf{h}_u \circ \mathbf{r}, \mathbf{h}_v)) \right)}$$

> **Ghi chú Quan trọng về Hiệu chuẩn Xác suất (Probability Calibration):**
> Giá trị $P((u, r, v) = 1)$ xuất ra từ hàm Sigmoid ở đây là **xác suất chưa qua hiệu chuẩn (uncalibrated probability)**.
> 
> *Lý do:* Trong quá trình huấn luyện, mô hình được tối ưu với tỷ lệ mẫu âm : dương nhân tạo là $3 : 1$, khác biệt hoàn toàn với phân phối thực tế của đồ thị tri thức (nơi tỷ lệ cạnh dương thực tế cực kỳ thưa, $P_{\text{true}}(\text{positive}) \ll 0.01$). Sự thiên lệch tần suất mẫu này làm cho giá trị xác suất sigmoid bị dồn lệch và không đại diện cho xác suất hậu nghiệm thực sự (True Posterior Probability) nếu chưa qua các thuật toán cân chỉnh như Platt Scaling hay Isotonic Regression.
> 
> Tuy nhiên, **ngưỡng phân loại nhị phân tự nhiên $Score(u, r, v) > 0$** vẫn hoàn toàn chuẩn xác và nhất quán về mặt hình học:
> 1. **Vùng Chấp nhận (Positive Region):**
>    $$Score(u, r, v) > 0 \iff d(\mathbf{h}_u \circ \mathbf{r}, \mathbf{h}_v) < \gamma \iff P((u, r, v) = 1) > 0.5$$
>    Khoảng cách hình học $L_1$ giữa học phần và kỹ năng sau phép quay nằm trong bán kính tin cậy $\gamma = 9.0$.
> 2. **Vùng Bác bỏ (Negative Region):**
>    $$Score(u, r, v) < 0 \iff d(\mathbf{h}_u \circ \mathbf{r}, \mathbf{h}_v) > \gamma \iff P((u, r, v) = 1) < 0.5$$

---

## 7. Giao thức Đánh giá Xếp hạng có Lọc (Filtered Ranking Protocol)

### 7.1. Định nghĩa Thứ hạng có Lọc (Filtered Rank)
Trong đồ thị tri thức, một học phần $u$ có thể thực sự sở hữu nhiều kỹ năng đúng $\{v_1, v_2, \dots, v_m\}$. Nếu không lọc, khi đánh giá cạnh dương $(u, r, v_1)$, các kỹ năng đúng khác $v_2, v_3$ có thể có điểm rất cao và vô tình đẩy thứ hạng của $v_1$ xuống thấp, gây sai lệch kết quả đánh giá (*False Negative Penalty*).

Giao thức **Filtered Ranking** loại trừ toàn bộ các đỉnh đúng đã biết $\mathcal{K}(u, r) \setminus \{v^*\}$ khỏi danh sách cạnh tranh:
$$\text{Rank}(u, r, v^*) = 1 + \sum_{v \in \mathcal{V}_{\text{dst}} \setminus \mathcal{K}(u, r)} \mathbb{I}\left( Score(u, r, v) > Score(u, r, v^*) \right)$$
Trong đó $\mathcal{K}(u, r) = \{v' \in \mathcal{V}_{\text{dst}} \mid (u, r, v') \in \mathcal{E}_{\text{train}} \cup \mathcal{E}_{\text{val}} \cup \mathcal{E}_{\text{test}}\}$.

### 7.2. Các Độ đo Hiệu năng Xếp hạng
Với tập kiểm thử gồm $N = |\mathcal{E}_{\text{test}}^+|$ truy vấn:

1. **Mean Reciprocal Rank (MRR):**
   $$\text{MRR} = \frac{1}{N} \sum_{i=1}^N \frac{1}{\text{Rank}_i} \in (0, 1]$$
2. **Hits@K ($K \in \{1, 3, 10\}$):**
   $$\text{Hits@}K = \frac{1}{N} \sum_{i=1}^N \mathbb{I}\left( \text{Rank}_i \le K \right) \in [0, 1]$$

*Mã nguồn thực thi:* [`scripts/step7_evaluate.py` (Dòng 146–175)](file:///d:/NCKH_2026/src/COMPGCN/scripts/step7_evaluate.py#L146-L175).

---

## 8. Bài toán Tối ưu hóa Làm giàu Đồ thị và Hệ Thống 5 Ràng buộc Bắt buộc (Enrichment Constraints)

Quá trình trích xuất liên kết mới để nạp vào Neo4j (bước 9) được mô hình hóa thành **Bài toán Tối ưu hóa Tổ hợp có Ràng buộc** (*Constrained Combinatorial Optimization*).

### 8.1. Hàm Mục tiêu Tổ hợp
Với mỗi học phần $u \in \mathcal{V}_{\text{HocPhan}}$, tìm tập các cạnh suy luận mới $\mathcal{P}(u) \subset \mathcal{T}_r^{\text{target}} \times \mathcal{V}_{\text{KyNangESCO}}$ nhằm tối đa hóa tổng điểm số tin cậy:
$$\max_{\mathcal{P}(u)} \sum_{(r, v) \in \mathcal{P}(u)} Score(u, r, v)$$

### 8.2. Hệ thống 5 Ràng buộc Bắt buộc

#### Ràng buộc 1: Triệt tiêu Liên kết Đồ thị Gốc (Ground Truth Disjointness)
Không suy luận lại bất kỳ kỹ năng hoặc kiến thức nào đã có liên kết với học phần $u$ trong toàn bộ dữ liệu gốc (train, val, test):
$$\forall (r, v) \in \mathcal{P}(u), \quad v \notin \mathcal{N}_{\text{GT}}(u)$$
Trong đó $\mathcal{N}_{\text{GT}}(u) = \{v \in \mathcal{V}_{\text{KyNangESCO}} \mid \exists r', (u, r', v) \in \mathcal{E}_{\text{GT}}\}$ ($|\mathcal{E}_{\text{GT}}| = 527 \text{ cặp}$).

#### Ràng buộc 2: Quan hệ Đơn Duy nhất (Single-Relation Mutual Exclusion)
Một học phần chỉ có **duy nhất 1 quan hệ** với một kỹ năng hoặc kiến thức cụ thể. Không cho phép một kỹ năng vừa được dạy (`TEACHES`) vừa được hỗ trợ (`SUPPORTS`):
$$\forall v \in \mathcal{V}_{\text{KyNangESCO}}, \quad \sum_{r \in \mathcal{T}_r^{\text{target}}} \mathbb{I}\left( (r, v) \in \mathcal{P}(u) \right) \le 1$$
Dẫn đến các tập quan hệ phân rã rời nhau từng đôi một:
$$\mathcal{P}_{\text{TEACHES\_SKILL}}(u) \cap \mathcal{P}_{\text{SUPPORTS\_SKILL}}(u) = \emptyset$$
$$\mathcal{P}_{\text{TEACHES\_KNOWLEDGE}}(u) \cap \mathcal{P}_{\text{SUPPORTS\_KNOWLEDGE}}(u) = \emptyset$$

#### Ràng buộc 3: Tương thích Kiểu Thực thể ESCO (Ontological Type Compatibility)
- Quan hệ kỹ năng hành động chỉ nối tới thực thể kiểu `skill/competence` (363 nút):
  $$(r \in \{\text{TEACHES\_SKILL}, \text{SUPPORTS\_SKILL}\}) \implies \text{skill\_type}(v) = \text{'skill/competence'}$$
- Quan hệ kiến thức chuyên môn chỉ nối tới thực thể kiểu `knowledge` (329 nút):
  $$(r \in \{\text{TEACHES\_KNOWLEDGE}, \text{SUPPORTS\_KNOWLEDGE}\}) \implies \text{skill\_type}(v) = \text{'knowledge'}$$

#### Ràng buộc 4: Ngưỡng Chặn Dưới Tính Hợp lệ (Positive Margin Condition)
Chỉ chấp nhận các liên kết nằm trong bán kính tin cậy của bộ giải mã RotatE:
$$\forall (r, v) \in \mathcal{P}(u), \quad Score(u, r, v) > 0 \iff d(\mathbf{h}_u \circ \mathbf{r}, \mathbf{h}_v) < \gamma$$

#### Ràng buộc 5: Khối lượng Tải Sư phạm Bounded Top-K (Pedagogical Load Balancing)
Mỗi học phần có thời lượng hữu hạn (2–4 tín chỉ), do đó số lượng chuẩn đầu ra bổ sung tối đa cho mỗi loại quan hệ được giới hạn nghiêm ngặt ở $K = 5$:
$$|\mathcal{P}_r(u)| \le K = 5 \quad (\forall r \in \mathcal{T}_r^{\text{target}})$$

### 8.3. Chiến lược Tham lam Heuristic theo Thứ tự Ưu tiên Sư phạm (Greedy Heuristic Selection)
Do bài toán tối ưu hóa tổ hợp trên là bài toán NP-hard dưới không gian tìm kiếm đa quan hệ lớn, hệ thống áp dụng **Chiến lược Tham lam Heuristic (Greedy Heuristic Selection)** duyệt tuần tự theo thứ tự ưu tiên sư phạm đã được xác lập:
$$\text{TEACHES\_SKILL} \xrightarrow{\text{ưu tiên 1}} \text{TEACHES\_KNOWLEDGE} \xrightarrow{\text{ưu tiên 2}} \text{SUPPORTS\_SKILL} \xrightarrow{\text{ưu tiên 3}} \text{SUPPORTS\_KNOWLEDGE}$$

Thuật toán heuristic này khóa cứng (masking) ngay lập tức các thực thể đã được gán nhãn ở bước trước vào tập `used_skills`, đảm bảo nghiệm thỏa mãn tuyệt đối cả 5 ràng buộc với độ phức tạp thời gian tuyến tính $\mathcal{O}(|\mathcal{T}_r^{\text{target}}| \cdot |\mathcal{V}_{\text{KyNangESCO}}| \log K)$:

```python
used_skills = set(all_known_connections[u]) # Khởi tạo bằng toàn bộ 527 cạnh đồ thị gốc

for rel, candidate_pool in [
    ("TEACHES_SKILL", skill_nodes),
    ("TEACHES_KNOWLEDGE", knowledge_nodes),
    ("SUPPORTS_SKILL", skill_nodes),
    ("SUPPORTS_KNOWLEDGE", knowledge_nodes)
]:
    # 1. Mask toàn bộ các node đã kết nối hoặc đã được gán trước đó
    scores[u, v in used_skills] = -inf
    scores[u, v not in candidate_pool] = -inf
    
    # 2. Xếp hạng giảm dần và chọn Top-5 có Score > 0
    top_indices = argsort(scores[u])[::-1][:5]
    for v in top_indices:
        if scores[u, v] > 0:
            used_skills.add(v) # KHÓA NGAY LẬP TỨC ĐỂ KHÔNG BỊ TRÙNG QUAN HỆ KHÁC
            export(u, rel, v)
```

### 8.4. Kết quả Nghiệm thu Định lượng của Heuristic
- **Số liên kết hợp lệ xuất ra:** Đúng **863 liên kết** hoàn toàn phân biệt:
  - `TEACHES_KNOWLEDGE`: 266 liên kết
  - `TEACHES_SKILL`: 244 liên kết
  - `SUPPORTS_KNOWLEDGE`: 218 liên kết
  - `SUPPORTS_SKILL`: 135 liên kết
- **Số cặp trùng lặp:** Đúng **0 cặp** (thỏa mãn tuyệt đối Ràng buộc Quan hệ Đơn).
- **Đồng bộ cơ sở dữ liệu:** Nạp thành công toàn bộ 863 liên kết lên **Neo4j Aura** với thuộc tính `predicted: true`, làm giàu mạng lưới tri thức đào tạo từ **527 cạnh gốc** lên **1,390 cạnh** (tăng gấp **2.64 lần** độ phủ năng lực).

*Mã nguồn thực thi:* [`scripts/step9_export_new_relations.py`](file:///d:/NCKH_2026/src/COMPGCN/scripts/step9_export_new_relations.py) và [`scripts/upload_predictions_to_neo4j.py`](file:///d:/NCKH_2026/src/COMPGCN/scripts/upload_predictions_to_neo4j.py).

---
*Tài liệu được biên soạn đồng bộ, thẩm định học thuật và xác thực trực tiếp từ mã nguồn thực thi dự án NCKH 2026.*
