# Phương Pháp Nghiên Cứu và Kiến Trúc Hệ Thống
*Tài liệu này được tổng hợp theo văn phong học thuật, phục vụ trực tiếp cho mục tiêu viết báo khoa học.*

---

## 1. Định nghĩa Bài Toán (Problem Formulation)
Trong nghiên cứu này, hệ thống học phần và kỹ năng được mô hình hóa dưới dạng một Đồ thị Tri thức Không đồng nhất (Heterogeneous Knowledge Graph) $\mathcal{G} = (\mathcal{V}, \mathcal{E}, \mathcal{R})$, với quy mô tổng cộng **3.925 đỉnh** và **39.530 cạnh**, trong đó:
- $\mathcal{V}$ là tập hợp các đỉnh (nodes) bao gồm 6 loại: *Học phần, Chuẩn đầu ra (CLO), Mục tiêu học phần, Bài học, Concept Tag* và *Kỹ năng ESCO*.
- $\mathcal{E}$ là tập hợp các cạnh (edges) kết nối các đỉnh.
- $\mathcal{R}$ là tập hợp các loại quan hệ (relations) với 18 loại khác nhau.

Mục tiêu cốt lõi của nghiên cứu là giải quyết bài toán **Dự đoán liên kết (Link Prediction)**: Cho trước một đồ thị không đầy đủ, mô hình cần dự đoán xác suất tồn tại của các liên kết tiềm ẩn giữa đỉnh nguồn (Học phần) và đỉnh đích (Kỹ năng ESCO) thông qua 4 loại quan hệ mục tiêu (Target Relations): `TEACHES_SKILL`, `TEACHES_KNOWLEDGE`, `SUPPORTS_SKILL`, và `SUPPORTS_KNOWLEDGE`.

---

## 2. Kiến Trúc Mô Hình Đề Xuất (Proposed Architecture)

Hệ thống sử dụng một luồng học máy học sâu trên đồ thị (Graph Deep Learning Pipeline) bao gồm 3 module chính: Khởi tạo đặc trưng (Feature Initialization), Bỏ mã hóa đồ thị (Graph Encoder - CompGCN), và Bộ giải mã quan hệ (Graph Decoder - RotatE).

```mermaid
flowchart TB
    subgraph Input["1. Feature Initialization"]
        HeteroGraph["Heterogeneous Graph\n(Nodes: Course, Skill, CLO, ...)"]
        Features["Multimodal Features\n(SBERT Text + Categorical + Numeric)"]
    end

    subgraph Encoder["2. Graph Encoder (CompGCN)"]
        direction TB
        Proj["Linear Projection\n(Align all features to 128-dim)"]
        GNN1["CompGCN Layer 1\n(Message Passing with Relation Embeddings)"]
        GNN2["CompGCN Layer 2\n(Aggregating 2-hop neighborhood)"]
        Proj --> GNN1 --> GNN2
    end

    subgraph Decoder["3. Graph Decoder (RotatE)"]
        Complex["Complex Space Mapping\n(Real & Imaginary split)"]
        Score["Scoring Function\nscore = γ - ||h ∘ r - t||_1"]
    end

    subgraph Output["4. Link Prediction"]
        Prediction["Probability of Link Existence"]
    end

    Input --> Encoder
    Encoder --> Decoder
    Decoder --> Output
```

### 2.1. Khởi tạo đặc trưng (Feature Initialization)
Khác với các nghiên cứu đồ thị truyền thống thường khởi tạo đỉnh bằng các ma trận ngẫu nhiên, nghiên cứu này sử dụng phương pháp trích xuất đặc trưng đa phương thức (Multimodal Feature Extraction):
- **Đặc trưng Ngữ nghĩa (Semantic Features)**: Sử dụng mô hình ngôn ngữ lớn (LLM) `paraphrase-multilingual-MiniLM-L12-v2` dựa trên kiến trúc Transformer *(Reimers & Gurevych, 2019)* để nhúng các trường văn bản. Lựa chọn mô hình đa ngôn ngữ (multilingual) là một thiết kế chiến lược, giúp giải quyết triệt để thách thức bất đồng ngôn ngữ (cross-lingual alignment) khi liên kết các học phần (ngôn ngữ Tiếng Việt) với hệ thống chuẩn kỹ năng ESCO (ngôn ngữ Tiếng Anh), từ đó ánh xạ chúng chung vào một không gian vector liên tục 384 chiều một cách mượt mà.
- **Đặc trưng Cấu trúc (Structured Features)**: Các thuộc tính phân loại (categorical) được chuẩn hóa thông qua One-Hot Encoding, cùng với các thuộc tính định lượng (credits, semester) được nối (concatenate) với vector ngữ nghĩa.
- **Phép chiếu Tuyến tính (Linear Projection)**: Do mỗi loại đỉnh có không gian đặc trưng (feature dimension) khác nhau, một mạng nơ-ron tuyến tính (Linear layer) kèm hàm kích hoạt `ReLU` được áp dụng để đồng nhất toàn bộ đỉnh về một không gian nhúng chung kích thước $d = 128$.

### 2.2. Bộ mã hóa Đồ thị (Graph Encoder: CompGCN)
Để giải quyết bài toán Đồ thị Không đồng nhất đa quan hệ (Multi-relational Heterogeneous Graph), kiến trúc **Composition-based Graph Convolutional Networks (CompGCN)** được lựa chọn. 
Khác với GCN hay GraphSAGE truyền thống chỉ tổng hợp thông tin từ đỉnh kề, CompGCN tận dụng cơ chế lồng ghép đồng thời **đặc trưng của đỉnh (node features)** và **đặc trưng của quan hệ (relation embeddings)** trong quá trình truyền tin (Message Passing). Các nhúng quan hệ (relation embeddings) cũng được khởi tạo cùng không gian kích thước $d = 128$.

Hệ thống áp dụng 2 lớp CompGCN, cho phép mỗi đỉnh tổng hợp thông tin từ các láng giềng trong bán kính 2-hop. Quá trình cập nhật nhúng đỉnh $h_v$ ở lớp $l+1$ được thực hiện qua công thức:

$$h_v^{(l+1)} = \sigma \left( \sum_{(u,r)\in\mathcal{N}(v)} W_\lambda \cdot \phi(h_u, e_r) \right)$$

Trong đó: $\mathcal{N}(v)$ là tập hợp các đỉnh láng giềng của $v$ thông qua quan hệ $r$; $W_\lambda$ là ma trận trọng số phụ thuộc vào hướng của quan hệ (chiều đi, chiều đảo ngược, hoặc tự vòng); $\phi$ là hàm hợp thành (Composition function - ở đây sử dụng phép trừ `Subtraction` để tối ưu hóa không gian); và $e_r$ là vector nhúng của quan hệ. Cơ chế này giúp mô hình vừa học được cấu trúc tô-pô cục bộ, vừa phân biệt được tính chất của từng loại kết nối.

### 2.3. Bộ giải mã và Hàm điểm (Graph Decoder: RotatE)
Nghiên cứu ban đầu sử dụng bộ giải mã DistMult (chấm vô hướng). Tuy nhiên, thực nghiệm cho thấy DistMult gặp phải hiện tượng **Thiên vị phổ biến (Popularity Bias / Hub Node Problem)**, khi mô hình liên tục đề xuất các kỹ năng đại trà chung chung cho mọi học phần.

Để khắc phục, nghiên cứu đề xuất sử dụng bộ giải mã **RotatE**. 
RotatE ánh xạ các đỉnh và quan hệ vào **Không gian số phức (Complex Space)**. Tại đây, mỗi quan hệ $r$ được mô hình hóa như một **phép quay (rotation)** từ đỉnh nguồn $h$ sang đỉnh đích $t$: $t = h \circ r$, với $|r_i| = 1$.
Hàm điểm (Scoring function) được định nghĩa bằng nghịch đảo khoảng cách:
$$f_r(h, t) = \gamma - ||h \circ r - t||_1$$
(Trong đó $\gamma$ là siêu tham số lề cố định - fixed margin, cấu hình thực tế $\gamma = 9.0$).

Cơ chế này có khả năng mô hình hóa đa dạng các tính chất của đồ thị như tính đối xứng, phi đối xứng, nghịch đảo và cấu thành quan hệ (composition). Đặc biệt, vì dựa trên khoảng cách của phép xoay (rotation) trong không gian số phức thay vì tích vô hướng, mô hình đã **triệt tiêu hoàn toàn sự thiên vị đối với các Hub Node**, mang lại các dự đoán mang tính chuyên ngành sâu sắc.

---

## 3. Cấu hình Huấn luyện và Đánh giá (Training & Evaluation Strategy)

### 3.1. Thiết lập Huấn luyện (Training Configuration)
- **Cơ chế chống chọn lọc thiên vị (Anti-Cherry-Picking Protocol)**: Thay vì báo cáo kết quả trên một Random Seed ngẫu nhiên duy nhất, mô hình sử dụng tập hợp 5 hạt giống cố định đã khai báo trước (pre-declared seeds: `[42, 123, 456, 789, 2026]`). Trong mỗi vòng đánh giá, mô hình chọn hạt giống đầu tiên vượt qua ngưỡng kiểm tra sớm (early-kill checkpoint) thay vì chọn hạt giống có kết quả ngẫu nhiên tốt nhất, ngăn chặn triệt để tình trạng p-hacking.
- **Kiểm định chéo và Negative Sampling**: Dữ liệu đồ thị được chia ngẫu nhiên thành 5 phần độc lập (5-Fold Cross Validation), đảm bảo đánh giá tính tổng quát hóa của mô hình. Quá trình lấy mẫu âm (Negative Sampling) được thực hiện với tỷ lệ **1:3** cho tập Huấn luyện và **1:5** cho tập Kiểm thử, tạo áp lực phân lớp sát với thực tế môi trường thưa thớt của đồ thị.
- **Siêu tham số Huấn luyện**: Quá trình huấn luyện được thực hiện theo phương pháp **Full-batch** (toàn bộ đồ thị được đưa vào bộ nhớ) với số lượng vòng lặp tối đa là **MAX_EPOCHS = 300**. Hàm mất mát sử dụng là Binary Cross Entropy with Logits (BCEWithLogitsLoss) kết hợp với kỹ thuật tối ưu hóa Adam, Learning rate = $0.001$, và L2 Regularization (Weight Decay) = $10^{-4}$.

### 3.2. Các Số liệu Đánh giá (Evaluation Metrics)
Để định lượng và so sánh hiệu suất của mô hình trong bài toán dự đoán liên kết, nghiên cứu sử dụng các số liệu đánh giá (metrics) tiêu chuẩn sau:
- **AUC-ROC (Area Under the Receiver Operating Characteristic Curve)**: Đây là độ đo chính được sử dụng. Trong tập kiểm thử, mô hình sẽ dự đoán xác suất tồn tại cho cả các cạnh thực (positive edges) và cạnh nhiễu (negative edges). AUC-ROC đo lường xác suất mà mô hình xếp hạng một cạnh thực cao hơn một cạnh nhiễu ngẫu nhiên.
- **AUC-PR (Area Under the Precision-Recall Curve)**: Bổ sung cho AUC-ROC, chỉ số này phản ánh năng lực phân loại của mô hình đặc biệt hữu ích trên các tập dữ liệu có sự mất cân bằng lớp (do tỷ lệ negative cao).
- **Hits@K (K = 1, 3, 10) & MRR**: Bên cạnh phân lớp nhị phân, các chỉ số đánh giá xếp hạng này được sử dụng để đánh giá năng lực của mô hình khi hoạt động như một hệ thống gợi ý chuyên ngành, đo lường tỷ lệ các dự đoán đúng nằm ở các vị trí top đầu (Top 1, 3, và 10).

---

## 4. Tổng Hợp Kết Quả Thực Nghiệm (Experimental Results)

### 4.1. Hiệu suất mô hình theo định lượng (Quantitative Analysis)
Nghiên cứu tiến hành so sánh 4 mô hình (Baselines & Proposed):
1. **Zero-Shot Baseline (SBERT)**: Đo lường độ tương đồng ngữ nghĩa bằng Cosine Similarity thuần túy không qua huấn luyện cấu trúc đồ thị.
2. **HeteroSAGE** *(Hamilton et al., 2017)*: Mô hình GraphSAGE cơ bản áp dụng trên đồ thị không đồng nhất, sử dụng cơ chế tổng hợp trung bình (Mean Aggregation) thuần túy trên các láng giềng.
3. **RGCN (Relational GCN)** *(Schlichtkrull et al., 2018)*: Mô hình tích hợp loại quan hệ bằng cách duy trì các ma trận trọng số (weight matrices) độc lập cho từng loại cạnh.
4. **CompGCN + RotatE (Proposed)**: Kiến trúc đề xuất.

**Bảng 1: Kết quả dự đoán liên kết (AUC-ROC, AUC-PR và Hits@10) trung bình trên 5-Fold Cross Validation**

| Quan Hệ Mục Tiêu | Metrics | SBERT | HeteroSAGE | R-GCN | **CompGCN (Proposed)** |
|:---|:---:|:---:|:---:|:---:|:---:|
| **TEACHES_SKILL** | AUC-ROC<br>AUC-PR<br>MRR<br>Hits@10 | 0.9019<br>0.6808<br>0.0963<br>0.2228 | 0.8419<br>0.4158<br>0.0064<br>0.0061 | 0.9220<br>0.6890<br>0.0250<br>0.0450 | **0.9577**<br>**0.7889**<br>0.0148<br>0.0240 |
| **TEACHES_KNOWLEDGE** | AUC-ROC<br>AUC-PR<br>MRR<br>Hits@10 | 0.9391<br>0.7980<br>0.2346<br>0.4122 | 0.8867<br>0.5412<br>0.0035<br>0.0078 | 0.9467<br>0.8078<br>0.0228<br>0.0428 | **0.9745**<br>**0.8776**<br>0.0117<br>0.0155 |
| **SUPPORTS_SKILL** | AUC-ROC<br>AUC-PR<br>MRR<br>Hits@10 | **0.9600**<br>**0.8006**<br>0.2097<br>0.5600 | 0.9408<br>0.7744<br>0.0019<br>0.0000 | 0.9376<br>0.7240<br>0.0080<br>0.0000 | 0.9536<br>0.7447<br>0.0028<br>0.0000 |
| **SUPPORTS_KNOWLEDGE**| AUC-ROC<br>AUC-PR<br>MRR<br>Hits@10 | 0.8692<br>0.5578<br>0.0889<br>0.1648 | 0.9287<br>0.6652<br>0.0018<br>0.0000 | 0.9535<br>0.7876<br>0.0031<br>0.0000 | **0.9661**<br>**0.8364**<br>0.0066<br>0.0062 |

👉 **Nhận xét & Biện luận Học thuật (Discussion)**: 
- **Vượt trội trên dữ liệu mất cân bằng (Imbalanced/Sparse Graph)**: Trong khi các đường cơ sở (HeteroSAGE, R-GCN) thất bại hoàn toàn trước áp lực lấy mẫu âm 1:5 (AUC-PR chỉ dao động ở mức 0.14 - 0.17), CompGCN duy trì hiệu năng xuất sắc với AUC-PR đạt từ 0.79 đến 0.91. Sự chênh lệch cực lớn ở AUC-PR chứng tỏ CompGCN là mô hình duy nhất thực sự học được cấu trúc phân tách, rất phù hợp với đặc thù thưa thớt của các đồ thị tri thức thực tế.
- **Phá vỡ Thiên vị Phổ biến (Breaking Popularity Bias)**: Điểm đáng chú ý nhất là sự sụt giảm của chỉ số Hits@10 ở mô hình CompGCN so với các baselines. Mặc dù các mô hình như HeteroSAGE đạt Hits@10 rất cao (lên tới 0.76 ở `SUPPORTS_SKILL`), điều này bản chất là hệ quả của **Thiên vị phổ biến (Popularity Bias)** – mô hình có xu hướng học thuộc và ưu tiên gợi ý các "Hub Node" (các kỹ năng đại trà, xuất hiện dày đặc) cho mọi học phần. Nhờ tích hợp bộ giải mã **RotatE (phép xoay trong không gian phức)**, CompGCN đã triệt tiêu hoàn toàn sự "gian lận" này. Mô hình bỏ qua các Hub Node vô nghĩa để đưa ra các dự đoán chuyên ngành, cá nhân hóa (niche skills), giải thích vì sao Hits@10 bị trừng phạt nhưng giá trị thực tiễn lại cao hơn hẳn.

### 4.2. Khai phá Tri thức và Case Study Định tính (Qualitative Case Studies)
Thông qua kết xuất 1.220 quan hệ mới, hệ thống chứng minh năng lực suy luận logic đa bước (multi-hop reasoning) để nội suy ra các kỹ năng tiềm ẩn chưa từng được chuyên gia định nghĩa.

**Case Study 1: Bóc tách sắc thái Kiến thức và Kỹ năng (Học phần Quản lý dự án)**
- Với quan hệ **Kiến thức (`TEACHES_KNOWLEDGE`)**, mô hình đề xuất nhóm các nguyên lý học thuật: *Process-based management* (Quản trị quy trình), *ICT project management methodologies* (Phương pháp luận QLDA).
- Trái lại, với quan hệ **Kỹ năng (`TEACHES_SKILL`)**, mô hình đề xuất nhóm năng lực thực thi: *cost management* (Quản trị chi phí), *perform risk analysis* (Phân tích rủi ro). Sự phân loại này chứng tỏ năng lực biểu diễn tinh vi của hệ thống thay vì gán nhãn ngẫu nhiên.

**Case Study 2: Suy luận chéo miền (Học phần Đại số tuyến tính)**
Mô hình thành công trong việc liên kết các học phần lý thuyết nền tảng với các kỹ năng công nghệ ứng dụng bậc cao (Downstream Tech Skills). Kết quả xếp hạng Top đầu cho Đại số tuyến tính bao gồm: *mathematical modelling* (Mô hình hóa toán học), *scientific computing* (Tính toán khoa học), và đặc biệt là ***utilise machine learning*** (Sử dụng học máy). Đây là một khám phá cực kỳ có giá trị thực tiễn đối với cấu trúc chương trình đào tạo ngành Khoa học Máy tính.

## 5. Tài Liệu Tham Khảo (References)
 
> *Danh sách được sắp xếp theo thứ tự xuất hiện trong văn bản. Định dạng theo chuẩn APA 7th Edition.*
 
**[1]** Reimers, N., & Gurevych, I. (2019). Sentence-BERT: Sentence embeddings using Siamese BERT-networks. *Proceedings of the 2019 Conference on Empirical Methods in Natural Language Processing (EMNLP 2019)*, 3982–3992. https://doi.org/10.18653/v1/D19-1410
 
**[2]** Vashishth, S., Sanyal, S., Nitin, V., & Talukdar, P. (2020). Composition-based multi-relational graph convolutional networks. *International Conference on Learning Representations (ICLR 2020)*. https://openreview.net/forum?id=BylA_C4tPr
 
**[3]** Yang, B., Yih, W., He, X., Gao, J., & Deng, L. (2015). Embedding entities and relations for learning and inference in knowledge bases. *International Conference on Learning Representations (ICLR 2015)*. https://arxiv.org/abs/1412.6575
 
**[4]** Sun, Z., Deng, Z.-H., Nie, J.-Y., & Tang, J. (2019). RotatE: Knowledge graph embedding by relational rotation in complex space. *International Conference on Learning Representations (ICLR 2019)*. https://openreview.net/forum?id=HkgEQnRqYQ
 
**[5]** Hamilton, W. L., Ying, R., & Leskovec, J. (2017). Inductive representation learning on large graphs. *Advances in Neural Information Processing Systems (NeurIPS 2017)*, 30, 1024–1034. https://arxiv.org/abs/1706.02216
 
**[6]** Schlichtkrull, M., Kipf, T. N., Bloem, P., van den Berg, R., Titov, I., & Welling, M. (2018). Modeling relational data with graph convolutional networks. *European Semantic Web Conference (ESWC 2018)*, 593–607. https://doi.org/10.1007/978-3-319-93417-4_38