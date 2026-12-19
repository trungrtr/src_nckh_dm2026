# Tổng Quan Kiến Trúc Hệ Thống COMPGCN

Dựa trên tài liệu thiết kế và mã nguồn, hệ thống COMPGCN được thiết kế theo luồng học sâu trên đồ thị tri thức không đồng nhất (Heterogeneous Graph Deep Learning Pipeline). Bài toán cốt lõi là **Dự đoán liên kết (Link Prediction)** để khám phá liên kết tiềm ẩn giữa các Học phần (Tiếng Việt) và hệ thống Kỹ năng ESCO (Tiếng Anh).

## 1. Kiến trúc tổng thể (Pipeline 3 bước)

Hệ thống được chia thành 3 mô-đun liên kết chặt chẽ:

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

### Bước 1: Khởi tạo đặc trưng đa phương thức (Feature Initialization)
- **Đặc trưng ngữ nghĩa:** Sử dụng mô hình ngôn ngữ lớn `paraphrase-multilingual-MiniLM-L12-v2` (vector 384 chiều) giúp vượt qua rào cản ngôn ngữ.
- **Đặc trưng cấu trúc:** Áp dụng One-hot encoding đối với các trường phân loại và kết hợp trực tiếp các biến định lượng.
- **Phép chiếu tuyến tính (Linear Projection):** Đồng nhất kích thước vector của mọi loại đỉnh (vốn không đồng nhất về đặc trưng) về cùng không gian `d = 128`.

### Bước 2: Bộ mã hóa đồ thị (Graph Encoder) - `CompGCN`
- Sử dụng 2 lớp mạng Neural đồ thị (GNN) với bán kính truyền tin 2-hop.
- Điểm vượt trội: Không chỉ tổng hợp thông tin từ đỉnh láng giềng mà còn **nhúng cả đặc trưng của quan hệ (relation embeddings)** qua phép hợp thành trừ (`Subtraction`), giúp mô hình hiểu được bản chất khác nhau của các kết nối.
- (Hệ thống cũng hỗ trợ các Baseline `HeteroSAGE` và `R-GCN` để phục vụ đối chiếu, nằm trong thư mục `src_models/encoders/`).

### Bước 3: Bộ giải mã (Graph Decoder) - `RotatE`
- Đẩy dữ liệu vào **không gian số phức (Complex Space)**, coi mỗi quan hệ mục tiêu là một phép quay pha (rotation).
- Ưu điểm lớn nhất: Chống lại **hiện tượng Thiên vị phổ biến (Popularity bias)** - mô hình không chỉ đoán mò các kỹ năng phổ thông, đại trà mà thực sự có khả năng tập trung gợi ý các kỹ năng chuyên ngành sâu sắc cho từng môn.

## 2. Mục tiêu dự đoán (Target Relations)

Mô hình học từ toàn bộ 6 loại đỉnh và 18 loại quan hệ trên hệ sinh thái đồ thị. Tuy nhiên đầu ra dự đoán tập trung suy luận 4 liên kết sau giữa Học phần và Kỹ năng/Kiến thức:
1. `TEACHES_SKILL` (Dạy kỹ năng)
2. `TEACHES_KNOWLEDGE` (Dạy kiến thức)
3. `SUPPORTS_SKILL` (Bổ trợ kỹ năng)
4. `SUPPORTS_KNOWLEDGE` (Bổ trợ kiến thức)

## 3. Quy trình thực thi Pipeline

Toàn bộ quy trình từ dữ liệu thô ra kết quả cuối cùng được phân tách tự động qua thư mục `scripts/`:

```mermaid
sequenceDiagram
    participant D as Data CSV (Raw)
    participant E as Feature Engineering
    participant G as Graph Builder
    participant T as Model (Train & Eval)
    participant O as Predictions & Export

    D->>D: Step 1-2: Validate & Clean Data
    D->>E: Dữ liệu chuẩn hóa
    E->>E: Step 3: Extract SBERT & Scaling Features
    E->>G: Ma trận đặc trưng
    G->>G: Step 4: Khởi tạo Đồ thị Hetero (PyG)
    G->>T: Đồ thị hoàn chỉnh
    T->>T: Step 5-7: K-Fold Split, Huấn luyện (300 epochs)
    T->>T: Đánh giá Metrics (AUC-ROC, Hits@10)
    T->>O: Khám phá liên kết ẩn
    O->>O: Step 8-11: Trích xuất Case Study, Gộp và Xuất dữ liệu cuối
```

## 4. Bổ sung Chi tiết Kiến trúc & Huấn luyện (Phục vụ Báo cáo Khoa học)

### 4.1. Architecture Overview (Tổng quan kiến trúc)
- **Định nghĩa bài toán:** Hệ thống được định nghĩa dưới dạng Đồ thị tri thức $G=(\mathcal{V},\mathcal{E},\mathcal{R})$. Đầu vào (Input) là một đỉnh Học phần (Course), đầu ra (Output) là một danh sách các đỉnh Kỹ năng ESCO được xếp hạng dựa trên xác suất liên kết dự đoán. 
- **Kết nối module:** Module COMPGCN hấp thụ đồ thị tri thức đã được tinh chế từ phân hệ dữ liệu, biến đổi cấu trúc thành các vector nhúng (embeddings), rồi cung cấp các liên kết và điểm số này cho phân hệ Recommender để định tuyến học tập.

### 4.2. Training Objective (Mục tiêu huấn luyện)
- **Hàm Loss:** Tối ưu hóa bằng hàm **Binary Cross Entropy with Logits (BCEWithLogitsLoss)** kết hợp với điểm số dự đoán từ RotatE (sử dụng margin cố định $\gamma = 9.0$).
- **Negative Sampling:** Lấy mẫu âm tính khắt khe với tỷ lệ **1:3 cho tập Huấn luyện** và **1:5 cho tập Kiểm thử**.
- **Chia tập dữ liệu:** Dữ liệu được chia cạnh ngẫu nhiên thông qua **5-Fold Cross Validation**.

### 4.3. Implementation Details (Chi tiết triển khai và Siêu tham số)
- **Văn bản đầu vào (Học phần):** Sử dụng trường **Mô tả tóm tắt (Description)** (ưu tiên tiếng Anh, nếu thiếu tự động lùi về tiếng Việt/Tên học phần). Không sử dụng CLO hay Bài học vì chúng là các đỉnh độc lập trên đồ thị.
- **Trạng thái Encoder SBERT:** Mô hình ngôn ngữ LLM đa ngôn ngữ `paraphrase-multilingual-MiniLM-L12-v2` được **đóng băng (Frozen)** và trích xuất đặc trưng offline.
- **Các loại đỉnh bổ sung:** Đồ thị gồm tổng cộng 6 loại đỉnh: `HocPhan`, `KyNangESCO`, `CLO`, `MucTieuHocPhan`, `Bai`, và `ConceptTag`.
- **Toán tử Composition (CompGCN):** Sử dụng phép **Trừ (Subtraction)** ($\phi(h_u, e_r) = h_u - e_r$) để phá vỡ tính đối xứng.
- **Số layer GNN ($L$):** 2.
- **Hàm kích hoạt (Activation):** `ReLU`.
- **Khởi tạo Relation Embedding:** Phân phối **Xavier Uniform** ngẫu nhiên (128 chiều).
- **Tham số $\theta_r$ của RotatE:** **Không phải tham số tự do**, mà được kế thừa (lấy trực tiếp) từ relation embedding sinh ra bởi encoder CompGCN để đảm bảo quá trình học end-to-end.
- **Hyperparameters khác:** Hidden dimension: 128 | Optimizer: Adam | Learning Rate: 0.001 | L2 Weight Decay: $10^{-4}$ | Epochs: 300 | Random Seeds: `[42, 123, 456, 789, 2026]`.
- **Framework:** PyTorch & PyTorch Geometric (PyG).
