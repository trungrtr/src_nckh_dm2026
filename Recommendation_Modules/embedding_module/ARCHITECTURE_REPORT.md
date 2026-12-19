# Báo Cáo Kiến Trúc Tổng Thể: Graph Representation Learning & Course Recommendation System (Phase 2)

## 1. Tóm Tắt Mục Tiêu & Phương Pháp Nghiên Cứu
Hệ thống **Phase 2 (Embedding Module)** đóng vai trò cốt lõi trong chuỗi dự án NCKH 2026. Nhiệm vụ của hệ thống là ánh xạ Đồ thị Tri thức (Knowledge Graph) đa phương thức thành không gian vector học sâu, từ đó cung cấp một **API Chấm Điểm (Scoring Interface)** đánh giá mức độ tương thích giữa Môn học và Nghề nghiệp.
Thang điểm `[0, 100]` từ module này đóng vai trò là "Giá trị cốt lõi" (Value) cho bài toán Tối ưu hóa Khung chương trình bằng thuật toán Cái túi (Knapsack) ở Phase 3.

### Phương pháp nghiên cứu cốt lõi:
- **Knowledge Graph Representation Learning:** Học biểu diễn đồ thị tri thức để giải quyết bài toán "Cold-Start" (Gợi ý cho những môn học/nghề nghiệp chưa từng có liên kết trong lịch sử).
- **Heterogeneous Graph Neural Networks (GNN):** Xử lý đồ thị đa quan hệ (Học phần - Kỹ năng - Nghề nghiệp) và đa thuộc tính bằng mạng CompGCN/CompGAT.
- **Cross-Domain Recommender System:** Gợi ý chéo miền (từ miền Giáo dục sang miền Lao động ESCO) sử dụng thuật toán CSLS (Cross-Domain Similarity Local Scaling).
- **Hybrid Scoring (Knowledge-driven & Data-driven):** Kết hợp giữa tri thức chuyên gia (Explicit Path Score trên đồ thị Neo4j) và suy luận ngữ nghĩa của AI (Embed Score).

---

## 2. Công Nghệ & Thư Viện Lõi (Technology Stack)
- **Xử lý Đồ thị (Graph Processing):** `PyTorch Geometric (PyG)` cho kiến trúc CompGAT, `NetworkX` và `Neo4j` để lưu trữ và truy vấn cấu trúc ban đầu.
- **Xử lý Ngôn ngữ Tự nhiên (NLP & Semantic Search):** 
  - `sentence-transformers` với mô hình Bi-Encoder: `paraphrase-multilingual-MiniLM-L12-v2` (384 chiều) để nhúng đặc trưng ngữ nghĩa.
  - Mô hình Cross-Encoder: `cross-encoder/ms-marco-MiniLM-L-6-v2` để chấm điểm Re-ranking chống thiên kiến từ vựng.
- **Huấn luyện Mô hình học sâu (Deep Learning):** `PyTorch` với bộ tối ưu hóa `AdamW`, `CosineAnnealingLR`.
- **Đánh giá & Ma trận:** `NumPy`, `Scikit-learn` (Cosine Similarity), `Pandas`.

---

## 3. Kiến Trúc Mạng Nhúng Đồ Thị (Graph Neural Network Architecture)

Hệ thống sử dụng mạng **CompGAT (Compositional Graph Attention Network)**, kế thừa COMPGCN, để nhúng đa phương thức.

### 3.1 Khởi tạo Đặc trưng Đa phương thức (Multimodal Feature Initialization)
Thay vì chỉ dùng một bộ mã hóa văn bản duy nhất, hệ thống kết hợp nhiều luồng dữ liệu:
1. **Đặc trưng Ngữ nghĩa (SBERT):** Text embedding (384 chiều) từ Tên môn, Mô tả kỹ năng, CLO.
2. **Đặc trưng Phân loại (One-Hot Encoding):** Các tính chất nghiệp vụ như `loai_hoc_phan` (Bắt buộc/Tự chọn), `skill_type`.
3. **Đặc trưng Định lượng (Numeric):** `so_tin_chi_tong`, `hoc_ky_goi_y` đã chuẩn hóa.

Kết quả: `HocPhan` (391 chiều), `KyNangESCO` (392 chiều), `NgheNghiepESCO` (384 chiều).

### 3.2 Per-Type Linear Projection & CompGAT
- **Tầng chiếu Tuyến tính (Linear Projection):** Đồng bộ hóa các không gian vector khác số chiều về một không gian nhúng chung kích thước `hidden_dim = 128` thông qua Linear + ReLU + Dropout.
- **CompGAT Layers:** Lan truyền thông tin 2 nhịp (Học phần $\rightarrow$ Kỹ năng $\rightarrow$ Nghề nghiệp). Tích hợp tham số trộn `Attention Lambda` để kết hợp trọng số học được từ Data-driven Attention và Tiền nghiệm (Prior Weight) từ ESCO.

### 3.3 Chiến lược Huấn luyện Đột phá (Robust Training Strategy)
Mô hình GNN được huấn luyện với các kỹ thuật chống "Sập mô hình" (Collapse) và bùng nổ đạo hàm:
- **Tối ưu hóa:** `AdamW` (lr=3e-4, weight_decay=1e-4), `Gradient Clipping` (max_norm=1.0) và Lịch trình học `Cosine Annealing`.
- **Semi-Hard Triplet Loss (Ghim cấu trúc):** Áp dụng cơ chế **Semi-Hard Negative Mining** (Margin=0.8) thay vì lấy ngẫu nhiên, giúp mô hình liên tục tự làm khó mình để tinh chỉnh ranh giới phân loại.
- **Edge-Weighted InfoNCE Loss:** Thay cho Logistic Loss truyền thống. InfoNCE được cấu hình với `Temperature = 0.15` (giúp giữ lại tính chất soft-clustering). Nhân với trọng số cạnh để ưu tiên các liên kết Essential.
- **Collapse Monitor:** Theo dõi sự phân tán của vector, tự động giảm LR nếu ma trận có dấu hiệu hội tụ về một điểm.

---

## 4. Thuật Toán Gợi Ý Lai: IWSPS (Importance-Weighted Semantic Path Scoring)

Thuật toán lai **IWSPS** tại quá trình Suy luận (Inference) quyết định điểm số cuối cùng, theo công thức:
$$ \text{Final\_Score} = 0.75 \times \text{Norm\_Path\_Score} + 0.25 \times \text{Norm\_Embed\_Score} $$

### 4.1 Điểm Đường Đi Ngữ Nghĩa (Explicit Path Score - Trọng số 75%)
Đây là thành phần "Ground Truth", quét trên CSDL đồ thị.
- **Trọng số ESCO (ESCO Weights):** Phân loại rõ `relationType` (Essential = 1.0, Optional = 0.5) và `skillType` (Skill = 1.0, Knowledge = 0.7).
- **Weighted Sum (Cộng dồn có phạt):** Thay vì dùng hàm `max()`, hệ thống sử dụng phép cộng dồn với hệ số suy giảm `Decay = 0.85`. Nhờ đó, một môn học "toàn diện" cung cấp 5 kỹ năng cốt lõi sẽ có điểm cao vượt trội so với môn học chỉ cung cấp 1 kỹ năng.
- **Global Normalization (Chuẩn hóa toàn cục):** Áp dụng biến đổi logarit (`log1p`) và chuẩn hóa theo bách phân vị thứ 95 (P95) trên toàn bộ không gian thay vì từng nghề. Giúp điểm số phản ánh chân thực độ mạnh/yếu tuyệt đối của môn học.

### 4.2 Điểm Biểu Diễn Vector (Implicit Embed Score - Trọng số 25%)
Giải quyết bài toán Cold-start bằng cách tìm kiếm ngữ nghĩa trong không gian vector 128 chiều.
- **CSLS (Cross-Domain Similarity Local Scaling):** Thuật toán chống hiện tượng "Hubness" (nhiễu cục bộ), triệt tiêu điểm số của các môn học chung chung xuất hiện ở mọi nơi (như Thể dục, Ngoại ngữ).
- **Shift + MinMax Scaling:** Dịch chuyển dải điểm CSLS về không gian dương trước khi chuẩn hóa, cứu sống 25% hệ số GNN thay vì cắt bỏ tàn nhẫn bằng hàm ReLU.
- **Surface Overlap Penalty:** Hàm phạt trừ đi 50% điểm Embed cho các môn học có hiện tượng trùng lặp từ vựng bề mặt (như chữ "Nhập môn") nhưng khác biệt về bản chất.

### 4.3 Re-ranking với Cross-Encoder (Tinh chỉnh Top 10)
Để khử triệt để sự thiên kiến từ vựng của mạng SBERT (Bi-encoder), Top 10 ứng viên được đưa qua mô hình **Cross-Encoder**. Khác với SBERT (chỉ nhúng từng câu riêng rẽ), Cross-Encoder đọc đồng thời và chú ý chéo (Cross-Attention) giữa tên nghề nghiệp và tên môn học, mang lại độ chính xác ngữ nghĩa gần bằng chuyên gia con người. 
Công thức hòa trộn tại bước cuối:
$$ \text{Blended\_Score} = 0.6 \times \text{IWSPS\_Score} + 0.4 \times \text{CrossEncoder\_Score} $$

---

## 5. Tổng Kết Kiến Trúc
Kiến trúc Phase 2 của hệ thống NCKH 2026 là sự kết hợp hoàn hảo giữa **Đồ thị tri thức chuyên gia (Symbolic AI)** và **Học sâu (Deep Learning Representation)**. Bằng việc giải quyết triệt để các rào cản kỹ thuật như Hubness, Model Collapse, Lexical Bias và Global Normalization, hệ thống đã cung cấp một thang điểm chất lượng cao, có độ dãn (granularity) cực tốt, sẵn sàng làm đầu vào hoàn hảo cho Bài toán Tối ưu hóa Knapsack ở Phase 3.
