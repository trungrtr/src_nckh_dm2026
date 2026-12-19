# Báo cáo Phân tích Kiến trúc Mã nguồn R-GCN (Dự đoán Quan hệ)

*Tài liệu này tổng hợp kết quả phân tích mã nguồn mô hình Relational Graph Convolutional Networks (R-GCN) để phục vụ cho việc review và đánh giá chuyên sâu.*

---

## 1. Thông tin chung
- **Mục tiêu mã nguồn:** Huấn luyện mô hình R-GCN cho bài toán **Link Prediction** (Dự đoán quan hệ/Hoàn thiện đồ thị tri thức).
- **Nền tảng (Framework):** Đang sử dụng **TensorFlow 1.x** (Xây dựng đồ thị tính toán tĩnh, sử dụng `tf.Session`, `tf.Variable`, placeholders).
- **Mẫu thiết kế (Design Pattern):** Mã nguồn được thiết kế linh hoạt theo **Decorator Pattern kết hợp Dependency Injection**. Các thành phần (layer, encoder, decoder) đều kế thừa từ lớp `Model` cơ sở và được lồng vào nhau qua tham chiếu `next_component`. Việc ủy quyền (delegate) qua hàm như `__delegate__` giúp luồng dữ liệu truyền qua các layer một cách tự động.

## 2. Phân tách Kiến trúc Pipeline
Mô hình tuân theo kiến trúc 2 khối tách biệt (lắp ráp tại `common/model_builder.py`):
1. **Encoder (Bộ mã hóa):** Làm nhiệm vụ trích xuất đặc trưng cấu trúc đồ thị, sử dụng phép tích chập đồ thị (Graph Convolution) để nhúng các thực thể thành các vector $N$ chiều.
2. **Decoder (Bộ giải mã/Scoring function):** Nhận vector nhúng của subject và object từ Encoder, kết hợp với vector nhúng của relation, sau đó sử dụng một hàm tính điểm (scoring function) để đánh giá mức độ hợp lệ của các bộ ba $(s, r, o)$.

## 3. Phân tích thành phần Encoder (R-GCN)
Triển khai cốt lõi của R-GCN nằm tại lớp `BasisGcn` (file `encoders/message_gcns/gcn_basis.py`). Mã nguồn **tuân thủ chính xác lý thuyết R-GCN gốc (Schlichtkrull et al., 2018)** với các đặc điểm:

- **Phân rã cơ sở (Basis Decomposition):** Thay vì cấp phát một ma trận trọng số $W_r$ riêng biệt cho từng quan hệ (điều này sẽ gây bùng nổ tham số), mô hình định nghĩa $W_r = \sum_{b=1}^B a_{rb} V_b$.
  - Ma trận $V_b$ là các hệ số chia sẻ chung (`self.W_forward`, `self.W_backward`).
  - Hệ số tuyến tính $a_{rb}$ phụ thuộc vào loại quan hệ r (`self.C_forward`, `self.C_backward`).
- **Xử lý cạnh nghịch đảo (Inverse Edges):** Đồ thị được thiết kế truyền tin theo cả chiều thuận (forward) và chiều nghịch (backward) với hai bộ trọng số độc lập. Đây là kỹ thuật cấu trúc đồ thị bắt buộc của R-GCN đối với bài toán Link Prediction.
- **Message Passing bằng Ma trận thưa (Sparse Matrices):** Phép lấy tổng thông điệp từ lân cận $\sum_{j \in \mathcal{N}_i^r}$ được tối ưu hóa qua phép nhân ma trận thưa (`tf.sparse_tensor_dense_matmul`) với ma trận liên kết (Incidence Matrix).
- **Chuẩn hóa đồ thị (Normalization):** Hệ số chuẩn hóa $1/c_{i,r}$ được tính toán sẵn và tích hợp trực tiếp vào trong ma trận Incidence.
- **Self-loops:** Các node luôn cộng thêm thông điệp tự thân (Self-loop) từ layer trước đó thông qua trọng số `W_self`.

*(Lưu ý: Mã nguồn cũng chứa các file như `bipartite_gcn.py` là một dạng biến thể thực nghiệm mở rộng không chuẩn R-GCN, nhưng luồng thực thi chính cấu hình `gcn_basis` thì bám sát tuyệt đối bài báo gốc).*

## 4. Phân tích thành phần Decoder
Các hàm tính điểm (Scoring Function) được cài đặt dạng module, hỗ trợ các mô hình nền tảng trong Knowledge Graph:
- **DistMult (`bilinear_diag.py`):** Sử dụng hàm song tuyến tính (Bilinear) với giả định ma trận quan hệ là một ma trận đường chéo.
- **ComplEx (`complex.py`):** Ánh xạ không gian vector sang không gian số phức, sử dụng phép liên hợp phức để xử lý tốt tính chất bất đối xứng (asymmetric) của các quan hệ có hướng.

## 5. Quá trình Nhúng (Embeddings)
Các vector nhúng được thiết kế độ đo tùy chỉnh thông qua file cấu hình (ví dụ: `settings/gcn_test_data.exp`):
- **Thực thể (Entities):** Khởi tạo từ one-hot vector, truyền qua lớp `AffineTransform` (bản chất là Embedding Lookup Table không có non-linearity). Các vector ban đầu (ví dụ: 50 chiều) sẽ được cập nhật liên tục qua các lớp tích chập R-GCN kế tiếp.
- **Quan hệ (Relations):** Giữ hai vai trò:
  1. Là tín hiệu *Type* để nội suy trọng số lan truyền $W_r$ (thông qua hệ số $a_{rb}$ trong Encoder).
  2. Được tạo một Bảng tra cứu (Lookup Table) độc lập qua lớp `RelationEmbedding` khởi tạo ngẫu nhiên, để phục vụ cho phép tính trong Decoder.
- Đầu ra tiêu chuẩn cho biểu diễn trung gian và nhúng cuối cùng thường là **50 chiều** (`CodeDimension=50`, `InternalEncoderDimension=50`), có thể tự do mở rộng qua config.

## 6. Lấy mẫu và Tối ưu (Sampling & Optimization)
- **Tối ưu RAM GPU:** Do đồ thị tri thức thường quá lớn để load hoàn toàn vào GPU, mô hình ứng dụng thuật toán lấy mẫu cạnh lân cận (**Edge Neighborhood Sampling**) để tạo ra các sub-graph theo từng Batch (thực hiện tại hàm `sample_edge_neighborhood` trong `train.py`).
- **Negative Sampling:** Quá trình huấn luyện sinh ra tự động các mẫu sai (triplets tiêu cực) để tính loss margin, có tích hợp Dropouts (trên cả liên kết đồ thị và thông điệp lan truyền) nhằm chống overfitting.

---
**TỔNG KẾT NHANH:** 
> Mã nguồn là một bản triển khai mẫu mực, có tổ chức module hóa xuất sắc và bám sát nguyên bản kiến trúc Relational GCN năm 2018. Điểm sáng là sự linh hoạt của Dependency Injection cho phép phối ghép/thay đổi nhanh các Encoder/Decoder. Hạn chế duy nhất từ góc độ MLOps hiện đại là mã nguồn bị ràng buộc vào TensorFlow 1.x (Static Graph), vốn khó debug và duy trì hơn so với PyTorch/TF2.x Eager Execution.
